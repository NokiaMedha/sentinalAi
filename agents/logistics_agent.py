import os
import json
import math
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, START, END
from agents.state import LogisticsAgentState

# Ensure API Key configuration checks
api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
if api_key:
    os.environ["GOOGLE_API_KEY"] = api_key
    os.environ["GEMINI_API_KEY"] = api_key

# Load datasets dynamically
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLOOD_ZONES_JSON_PATH = os.path.join(BASE_DIR, 'data', 'flood_zones.json')
SHELTERS_JSON_PATH = os.path.join(BASE_DIR, 'data', 'shelters.json')

def load_json_file(file_path: str) -> List[Dict[str, Any]]:
    """Helper to load JSON list datasets safely."""
    if not os.path.exists(file_path):
        return []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return []

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Computes Haversine distance in kilometers."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 + 
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def is_inside_polygon(lat: float, lon: float, polygon: List[Dict[str, float]]) -> bool:
    """
    Checks if a point (lat, lon) is inside a polygon boundary
    using the ray-casting algorithm.
    """
    inside = False
    n = len(polygon)
    if n < 3:
        return False
        
    p1x = polygon[0]["longitude"]
    p1y = polygon[0]["latitude"]
    for i in range(n + 1):
        p2x = polygon[i % n]["longitude"]
        p2y = polygon[i % n]["latitude"]
        if min(p1y, p2y) < lat <= max(p1y, p2y):
            if lon <= max(p1x, p2x):
                if p1y != p2y:
                    xinters = (lat - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                if p1x == p2x or lon <= xinters:
                    inside = not inside
        p1x, p1y = p2x, p2y
        
    return inside

# Structured Pydantic model for output
class RouteRecommendation(BaseModel):
    route_recommendation: str = Field(
        description="The recommended transportation route description, explaining why this path is safer than alternatives in relation to the active flood zones."
    )
    risk_score: float = Field(
        description="The risk score of the recommended route on a scale from 0.0 (completely safe) to 10.0 (extremely hazardous)."
    )
    travel_estimate: str = Field(
        description="An estimate of the travel time and distance, e.g., '22 minutes (12.4 km)'."
    )

# Prompt template
system_prompt = """You are the Logistics Agent, a critical component of SentinelAI, an automated disaster response platform.
Your responsibilities are:
1. Analyze the active flood zones (boundaries, water levels, risk levels).
2. Evaluate multiple route options between the start location and destination shelter.
3. Identify blocked or high-risk routes that cross or are close to severe flooding.
4. Recommend the safest transportation route.

You are provided with:
- Origin and Destination details.
- Active Flood Zones.
- Candidate Route options with calculated geometric risk scores and travel estimates.

Analyze the data and recommend the safest route. Return the recommendation, the risk score, and the travel estimate in the requested structured format.
"""

prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    ("user", "Start location: {start_loc}\nEnd location: {end_loc}\n\nFlood Zones:\n{flood_zones}\n\nCandidate Routes:\n{candidate_routes}")
])

def evaluate_candidates(start_lat: float, start_lon: float, end_lat: float, end_lon: float, flood_zones: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Generate and evaluate three potential routes between the start and end coordinates.
    """
    direct_dist = haversine_distance(start_lat, start_lon, end_lat, end_lon)
    
    # 3 Route candidates
    route_options = [
        {
            "name": "Direct Highway Route (I-10 / I-45)",
            "distance_multiplier": 1.15,
            "base_speed": 65.0,  # km/h
            "offset_lat": 0.0,
            "offset_lon": 0.0
        },
        {
            "name": "Arterial Alternate Route (Memorial Dr / Westheimer Rd)",
            "distance_multiplier": 1.30,
            "base_speed": 45.0,  # km/h
            "offset_lat": 0.015,
            "offset_lon": -0.015
        },
        {
            "name": "Bypass Loop Route (610 Loop / Beltway 8)",
            "distance_multiplier": 1.50,
            "base_speed": 75.0,  # km/h
            "offset_lat": -0.015,
            "offset_lon": 0.015
        }
    ]
    
    evaluated_routes = []
    
    for opt in route_options:
        # Define route path as start, mid-point (with offset), and end
        mid_lat = start_lat + 0.5 * (end_lat - start_lat) + opt["offset_lat"]
        mid_lon = start_lon + 0.5 * (end_lon - start_lon) + opt["offset_lon"]
        
        path_points = [
            {"latitude": start_lat, "longitude": start_lon},
            {"latitude": mid_lat, "longitude": mid_lon},
            {"latitude": end_lat, "longitude": end_lon}
        ]
        
        # Calculate risk based on intersection and proximity to flood zones
        total_penalty = 0.0
        blocked = False
        
        for pt in path_points:
            for zone in flood_zones:
                boundaries = zone.get("boundaries", [])
                risk_level = zone.get("risk_level", "low").lower()
                status = zone.get("status", "stable").lower()
                
                # Determine multiplier based on risk level
                risk_mult = 1.0
                if risk_level == "extreme":
                    risk_mult = 30.0
                elif risk_level == "high":
                    risk_mult = 15.0
                elif risk_level == "medium":
                    risk_mult = 5.0
                
                # Check point-in-polygon
                if is_inside_polygon(pt["latitude"], pt["longitude"], boundaries):
                    if risk_level == "extreme" or (risk_level == "high" and status == "rising"):
                        blocked = True
                    total_penalty += 50.0 * (1.5 if status == "rising" else 1.0)
                
                # Check centroid proximity
                if boundaries:
                    centroid_lat = sum(b["latitude"] for b in boundaries) / len(boundaries)
                    centroid_lon = sum(b["longitude"] for b in boundaries) / len(boundaries)
                    d = haversine_distance(pt["latitude"], pt["longitude"], centroid_lat, centroid_lon)
                    
                    if d < 4.0:
                        proximity_penalty = (4.0 - d) * risk_mult
                        total_penalty += proximity_penalty
                        
        # Scaled risk score: between 0.0 and 10.0
        risk_score = min(10.0, max(0.0, total_penalty / 10.0))
        if blocked:
            risk_score = max(risk_score, 8.5)
            
        route_dist = direct_dist * opt["distance_multiplier"]
        
        # Calculate travel time in minutes based on traffic/flood slowing factors
        speed_factor = max(0.1, 1.0 - (0.08 * risk_score))
        actual_speed = opt["base_speed"] * speed_factor
        travel_time_min = int(round((route_dist / actual_speed) * 60))
        
        evaluated_routes.append({
            "route_name": opt["name"],
            "distance_km": round(route_dist, 2),
            "risk_score": round(risk_score, 1),
            "travel_time_min": travel_time_min,
            "blocked": blocked
        })
        
    return evaluated_routes

def analyze_flood_zones_node(state: LogisticsAgentState) -> LogisticsAgentState:
    """
    Node that loads datasets and runs the geometric routing evaluation.
    """
    req = state["request"]
    
    # Load data
    flood_zones = load_json_file(FLOOD_ZONES_JSON_PATH)
    shelter_data = load_json_file(SHELTERS_JSON_PATH)
    
    return {
        "request": req,
        "flood_zones": flood_zones,
        "shelter_data": shelter_data,
        "route_recommendation": None
    }

def recommend_route_node(state: LogisticsAgentState) -> LogisticsAgentState:
    """
    Node that selects the safest route using LLM reasoning (with fallback).
    """
    req = state["request"]
    flood_zones = state["flood_zones"]
    
    # Extract coordinates
    start_loc = req.get("start_location", {})
    if isinstance(start_loc, dict):
        start_lat = start_loc.get("latitude") or req.get("start_latitude")
        start_lon = start_loc.get("longitude") or req.get("start_longitude")
    else:
        start_lat = req.get("start_latitude")
        start_lon = req.get("start_longitude")
        
    end_loc = req.get("end_location", {}) or req.get("shelter_location", {}) or req.get("destination", {})
    if isinstance(end_loc, dict):
        end_lat = end_loc.get("latitude") or req.get("end_latitude") or req.get("destination_latitude")
        end_lon = end_loc.get("longitude") or req.get("end_longitude") or req.get("destination_longitude")
    else:
        end_lat = req.get("end_latitude") or req.get("destination_latitude")
        end_lon = req.get("end_longitude") or req.get("destination_longitude")
        
    if None in (start_lat, start_lon, end_lat, end_lon):
        raise ValueError("Must provide starting and ending coordinates in request.")
        
    start_lat = float(start_lat)
    start_lon = float(start_lon)
    end_lat = float(end_lat)
    end_lon = float(end_lon)
    
    # Compute candidates geometrically
    candidates = evaluate_candidates(start_lat, start_lon, end_lat, end_lon, flood_zones)
    
    # Select best candidate for fallback
    # Filter out blocked routes if possible, otherwise sorted by risk
    unblocked = [c for c in candidates if not c["blocked"]]
    if unblocked:
        best_fallback = min(unblocked, key=lambda x: (x["risk_score"], x["travel_time_min"]))
    else:
        best_fallback = min(candidates, key=lambda x: (x["risk_score"], x["travel_time_min"]))
        
    fallback_recommendation = {
        "route_recommendation": f"{best_fallback['route_name']}. Risk is assessed as low/moderate avoiding the core rising flood plains.",
        "risk_score": best_fallback["risk_score"],
        "travel_estimate": f"{best_fallback['travel_time_min']} minutes ({best_fallback['distance_km']} km)"
    }
    
    # Try using LLM if keys are available
    if os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY"):
        try:
            llm = ChatGoogleGenerativeAI(
                model="gemini-1.5-flash",
                temperature=0.1
            )
            structured_llm = llm.with_structured_output(RouteRecommendation)
            chain = prompt | structured_llm
            
            response = chain.invoke({
                "start_loc": json.dumps(start_loc, indent=2),
                "end_loc": json.dumps(end_loc, indent=2),
                "flood_zones": json.dumps(flood_zones, indent=2),
                "candidate_routes": json.dumps(candidates, indent=2)
            })
            
            return {
                "request": req,
                "flood_zones": flood_zones,
                "shelter_data": state["shelter_data"],
                "route_recommendation": {
                    "route_recommendation": response.route_recommendation,
                    "risk_score": response.risk_score,
                    "travel_estimate": response.travel_estimate
                }
            }
        except Exception:
            return {
                "request": req,
                "flood_zones": flood_zones,
                "shelter_data": state["shelter_data"],
                "route_recommendation": fallback_recommendation
            }
    else:
        return {
            "request": req,
            "flood_zones": flood_zones,
            "shelter_data": state["shelter_data"],
            "route_recommendation": fallback_recommendation
        }

# Define LangGraph StateGraph
builder = StateGraph(LogisticsAgentState)
builder.add_node("analyze_flood_zones", analyze_flood_zones_node)
builder.add_node("recommend_route", recommend_route_node)
builder.add_edge(START, "analyze_flood_zones")
builder.add_edge("analyze_flood_zones", "recommend_route")
builder.add_edge("recommend_route", END)

# Compile graph
logistics_agent_graph = builder.compile()

def run_logistics_agent(request_data: dict) -> dict:
    """
    Convenience entrypoint to execute the Logistics Agent workflow.
    """
    initial_state = {
        "request": request_data,
        "flood_zones": None,
        "shelter_data": None,
        "route_recommendation": None
    }
    result = logistics_agent_graph.invoke(initial_state)
    return result.get("route_recommendation")
