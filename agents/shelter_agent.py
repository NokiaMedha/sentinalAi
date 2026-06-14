import os
import json
import math
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, START, END
from agents.state import ShelterAgentState

# Ensure API Key configuration checks
api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
if api_key:
    os.environ["GOOGLE_API_KEY"] = api_key
    os.environ["GEMINI_API_KEY"] = api_key

# Load dataset path dynamically
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHELTERS_JSON_PATH = os.path.join(BASE_DIR, 'data', 'shelters.json')

def load_shelters() -> List[Dict[str, Any]]:
    """Loads shelter data from the JSON file."""
    if not os.path.exists(SHELTERS_JSON_PATH):
        return []
    try:
        with open(SHELTERS_JSON_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return []

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Computes the great-circle distance between two points on the Earth's surface
    using the Haversine formula, returning distance in kilometers.
    """
    R = 6371.0  # Earth's radius in kilometers
    
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    
    a = (math.sin(dlat / 2) ** 2 + 
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c

# Define structured Pydantic output schema
class ShelterRecommendation(BaseModel):
    shelter_name: str = Field(
        description="The name of the recommended shelter."
    )
    distance: float = Field(
        description="The distance to the recommended shelter in kilometers."
    )
    available_capacity: int = Field(
        description="The available capacity of the recommended shelter."
    )

# Prompt setup
system_prompt = """You are the Shelter Agent, a critical component of SentinelAI, an automated disaster response platform.
Your responsibility is to recommend the best shelter for an emergency request based on:
1. Distance: Closest shelters are preferred.
2. Capacity: Shelters must have available capacity (> 0) and status must be 'open'.
3. Do not recommend shelters that are 'closed' or 'full' if there are alternative open shelters with capacity.

You are given a list of candidate shelters sorted by distance (closest first), containing their name, distance (in kilometers), available capacity, and status.
Analyze this list and recommend the single best shelter. Return only the recommended shelter name, distance, and available capacity in the specified structured format.
"""

prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    ("user", "Emergency Request Location:\n{request_details}\n\nCandidate Shelters:\n{candidate_shelters}")
])

def rule_based_recommendation(candidates: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Fallback heuristics for recommending a shelter when LLM is unavailable or fails.
    """
    # Filter for open shelters with available capacity
    valid_candidates = [
        c for c in candidates 
        if c["status"] == "open" and c["available_capacity"] > 0
    ]
    
    if valid_candidates:
        # candidates is already sorted by distance, so valid_candidates[0] is the closest open one with capacity
        best = valid_candidates[0]
        return {
            "shelter_name": best["name"],
            "distance": best["distance"],
            "available_capacity": best["available_capacity"]
        }
        
    # If no open shelter has available capacity, fall back to any open shelter (even if full/close to full)
    open_candidates = [c for c in candidates if c["status"] == "open"]
    if open_candidates:
        best = open_candidates[0]
        return {
            "shelter_name": best["name"],
            "distance": best["distance"],
            "available_capacity": best["available_capacity"]
        }
        
    # If absolutely nothing is open, pick the closest one as a last resort
    if candidates:
        best = candidates[0]
        return {
            "shelter_name": best["name"],
            "distance": best["distance"],
            "available_capacity": best["available_capacity"]
        }
        
    return {
        "shelter_name": "No shelters available",
        "distance": 0.0,
        "available_capacity": 0
    }

def process_shelters_node(state: ShelterAgentState) -> ShelterAgentState:
    """
    Node that loads shelters, calculates distance and available capacity,
    and sorts candidates by distance.
    """
    req = state["request"]
    
    # Extract coordinates
    loc = req.get("location", {})
    if isinstance(loc, dict):
        lat = loc.get("latitude") or req.get("latitude")
        lon = loc.get("longitude") or req.get("longitude")
    else:
        lat = req.get("latitude")
        lon = req.get("longitude")
        
    if lat is None or lon is None:
        raise ValueError("Request must contain latitude and longitude (flat or in 'location' object).")
        
    lat = float(lat)
    lon = float(lon)
    
    shelters = load_shelters()
    candidates = []
    
    for s in shelters:
        s_lat = s["location"]["latitude"]
        s_lon = s["location"]["longitude"]
        dist = haversine_distance(lat, lon, s_lat, s_lon)
        available_cap = s["capacity"] - s["current_occupancy"]
        
        candidates.append({
            "id": s["id"],
            "name": s["name"],
            "distance": round(dist, 2),
            "available_capacity": available_cap,
            "status": s["status"]
        })
        
    # Sort candidates by distance (closest first)
    candidates.sort(key=lambda x: x["distance"])
    
    return {
        "request": req,
        "candidates": candidates,
        "recommended_shelter": None
    }

def recommend_shelter_node(state: ShelterAgentState) -> ShelterAgentState:
    """
    Node that recommends the best shelter using the LLM (with fallback).
    """
    candidates = state["candidates"]
    req = state["request"]
    
    # Try using Gemini LLM first if API key is present
    if os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY"):
        try:
            llm = ChatGoogleGenerativeAI(
                model="gemini-1.5-flash",
                temperature=0.1
            )
            structured_llm = llm.with_structured_output(ShelterRecommendation)
            chain = prompt | structured_llm
            
            response = chain.invoke({
                "request_details": json.dumps(req, indent=2),
                "candidate_shelters": json.dumps(candidates, indent=2)
            })
            
            return {
                "request": req,
                "candidates": candidates,
                "recommended_shelter": {
                    "shelter_name": response.shelter_name,
                    "distance": response.distance,
                    "available_capacity": response.available_capacity
                }
            }
        except Exception as e:
            # Fallback on LLM execution failures
            fallback_res = rule_based_recommendation(candidates)
            return {
                "request": req,
                "candidates": candidates,
                "recommended_shelter": fallback_res
            }
    else:
        # Use rule-based recommendation if API key is missing
        fallback_res = rule_based_recommendation(candidates)
        return {
            "request": req,
            "candidates": candidates,
            "recommended_shelter": fallback_res
        }

# Define LangGraph StateGraph
builder = StateGraph(ShelterAgentState)
builder.add_node("process_shelters", process_shelters_node)
builder.add_node("recommend_shelter", recommend_shelter_node)
builder.add_edge(START, "process_shelters")
builder.add_edge("process_shelters", "recommend_shelter")
builder.add_edge("recommend_shelter", END)

# Compile the workflow graph
shelter_agent_graph = builder.compile()

def run_shelter_agent(request_data: dict) -> dict:
    """
    Convenience entrypoint to execute the Shelter Agent workflow.
    """
    initial_state = {
        "request": request_data,
        "candidates": None,
        "recommended_shelter": None
    }
    result = shelter_agent_graph.invoke(initial_state)
    return result.get("recommended_shelter")
