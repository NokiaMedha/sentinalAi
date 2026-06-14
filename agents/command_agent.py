import os
import json
import math
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, START, END
from agents.state import CommandAgentState

# Specialized agent runners
from agents.rescue_agent import run_rescue_agent
from agents.medical_agent import run_medical_agent
from agents.shelter_agent import run_shelter_agent, load_shelters
from agents.logistics_agent import run_logistics_agent, is_inside_polygon, load_json_file
from agents.scoring_engine import calculate_risk_score_from_request
from agents.explainability_agent import run_explainability_agent

# Ensure API Key configuration checks
api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
if api_key:
    os.environ["GOOGLE_API_KEY"] = api_key
    os.environ["GEMINI_API_KEY"] = api_key

# Load flood zones path dynamically
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLOOD_ZONES_JSON_PATH = os.path.join(BASE_DIR, 'data', 'flood_zones.json')

class UnifiedResponse(BaseModel):
    priority_level: str = Field(
        description="The final severity priority level (Critical, High, Medium, Low) calculated by the scoring engine."
    )
    medical_recommendation: Dict[str, Any] = Field(
        description="Consolidated medical information including hospital assignment, distance, and immediate first-aid actions."
    )
    shelter_recommendation: Dict[str, Any] = Field(
        description="Consolidated shelter recommendations including name, distance, and available capacity."
    )
    safe_route: Dict[str, Any] = Field(
        description="Consolidated safe route recommendation, risk score, and travel estimate."
    )
    action_plan: str = Field(
        description="A cohesive, step-by-step dispatch action plan instructing first responders and coordinate teams."
    )
    explanation: str = Field(
        description="A concise human-readable explanation for why the request was prioritized and what response timeline is recommended."
    )

# Prompt setup for the LLM consolidator
system_prompt = """You are the Command Agent, the primary orchestrator of SentinelAI's automated disaster response system.
Your responsibility is to compile a cohesive, unified response based on the outputs of our specialized sub-agents.

You are given:
- The emergency request details.
- Deterministic Severity/Priority Level.
- Medical Agent analysis & hospital recommendation.
- Shelter Agent recommendation.
- Logistics Agent safe route recommendation.

Consolidate all this information into a single structured response. Your Action Plan must be a unified, step-by-step strategy coordinating the rescue, first-aid instruction, hospital routing, and shelter evacuation routes.
"""

prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    ("user", "Emergency Request:\n{request}\n\nSeverity Priority:\n{severity_priority}\n\nMedical Recommendation:\n{medical_recommendation}\n\nShelter Recommendation:\n{shelter_recommendation}\n\nSafe Route:\n{safe_route}\n\nExplanation:\n{explanation}")
])

def calculate_severity_score(request_data: dict, flood_zones: list) -> dict:
    """
    Deterministic Severity Scoring Engine (Phase 5).
    Calculates a severity score (0-100) and maps it to a priority level.
    """
    score = 0
    
    # 1. Input severity attribute
    severity = request_data.get("severity", "low").lower()
    if severity == "critical":
        score += 30
    elif severity == "high":
        score += 20
    elif severity == "medium":
        score += 10
        
    # 2. Medical emergency flag
    if request_data.get("medical_emergency", False):
        score += 30
        
    # 3. Presence of vulnerable groups (elderly)
    if request_data.get("elderly_present", False):
        score += 20
        
    # 4. People count (5 points per person, capped at 30)
    people_count = request_data.get("people_count", 1)
    score += min(30, people_count * 5)
    
    # 5. Geolocation check: Intersect with active/high-risk flood zones
    loc = request_data.get("location", {})
    if isinstance(loc, dict):
        lat = loc.get("latitude") or request_data.get("latitude")
        lon = loc.get("longitude") or request_data.get("longitude")
    else:
        lat = request_data.get("latitude")
        lon = request_data.get("longitude")
        
    in_flood_zone = False
    flood_zone_name = "None"
    flood_zone_risk = "low"
    
    if lat is not None and lon is not None:
        lat = float(lat)
        lon = float(lon)
        for zone in flood_zones:
            boundaries = zone.get("boundaries", [])
            if boundaries and is_inside_polygon(lat, lon, boundaries):
                in_flood_zone = True
                flood_zone_name = zone.get("area_name", "Unknown")
                flood_zone_risk = zone.get("risk_level", "low").lower()
                break
                
    if in_flood_zone:
        if flood_zone_risk == "extreme":
            score += 30
        elif flood_zone_risk == "high":
            score += 20
        elif flood_zone_risk == "medium":
            score += 10
            
    # Cap final score at 100
    final_score = min(100, score)
    
    # Determine Priority Level based on threshold classes
    if final_score >= 80:
        priority_level = "Critical"
    elif final_score >= 55:
        priority_level = "High"
    elif final_score >= 30:
        priority_level = "Medium"
    else:
        priority_level = "Low"
        
    return {
        "score": final_score,
        "priority_level": priority_level,
        "in_flood_zone": in_flood_zone,
        "flood_zone_name": flood_zone_name
    }

def scoring_node(state: CommandAgentState) -> CommandAgentState:
    """Node running the deterministic scoring engine."""
    req = state["request"]
    flood_zones = load_json_file(FLOOD_ZONES_JSON_PATH)
    
    # Base emergency risk score from the disaster scoring engine.
    emergency_risk = calculate_risk_score_from_request(req)
    
    # Flood-zone informed severity score continues to provide context for priority mapping.
    severity_metrics = calculate_severity_score(req, flood_zones)
    severity_metrics["emergency_risk_score"] = emergency_risk["score"]
    severity_metrics["risk_breakdown"] = emergency_risk["breakdown"]
    
    return {
        "request": req,
        "severity_metrics": severity_metrics,
        "rescue_output": None,
        "medical_output": None,
        "shelter_output": None,
        "logistics_output": None,
        "final_response": None
    }

def rescue_node(state: CommandAgentState) -> CommandAgentState:
    """Node executing the Rescue Agent."""
    req = state["request"]
    priority = state["severity_metrics"]["priority_level"]
    
    # Run rescue agent
    res = run_rescue_agent(req)
    
    # Override priority level based on deterministic scoring engine
    res["assigned_priority"] = priority
    
    return {
        "rescue_output": res
    }

def medical_node(state: CommandAgentState) -> CommandAgentState:
    """Node executing the Medical Agent."""
    req = state["request"]
    med_res = run_medical_agent(req)
    return {
        "medical_output": med_res
    }

def shelter_node(state: CommandAgentState) -> CommandAgentState:
    """Node executing the Shelter Agent."""
    req = state["request"]
    sh_res = run_shelter_agent(req)
    return {
        "shelter_output": sh_res
    }

def logistics_node(state: CommandAgentState) -> CommandAgentState:
    """Node executing the Logistics Agent."""
    req = state["request"]
    shelter_out = state["shelter_output"]
    
    # Resolve shelter coordinate details
    dest_lat = None
    dest_lon = None
    
    if shelter_out and "shelter_name" in shelter_out:
        shelter_name = shelter_out["shelter_name"]
        for s in load_shelters():
            if s["name"] == shelter_name:
                dest_lat = s["location"]["latitude"]
                dest_lon = s["location"]["longitude"]
                break
                
    if dest_lat is None:
        # Defaults if not resolved
        dest_lat = 29.752143
        dest_lon = -95.358912
        
    start_loc = req.get("location") or {
        "latitude": req.get("latitude"),
        "longitude": req.get("longitude")
    }
    
    logistics_request = {
        "start_location": start_loc,
        "end_location": {
            "latitude": dest_lat,
            "longitude": dest_lon
        }
    }
    
    log_res = run_logistics_agent(logistics_request)
    return {
        "logistics_output": log_res
    }


def explainability_node(state: CommandAgentState) -> CommandAgentState:
    """Node executing the Explainability Agent."""
    req = state["request"]
    metrics = state["severity_metrics"] or {}
    explanation_res = run_explainability_agent(req, metrics)
    return {
        "explainability_output": explanation_res
    }


def build_fallback_action_plan(state: CommandAgentState) -> str:
    """Helper to generate a clean structured fallback plan text."""
    prio = state["severity_metrics"]["priority_level"]
    med = state["medical_output"] or {}
    sh = state["shelter_output"] or {}
    log = state["logistics_output"] or {}
    
    hosp = med.get("hospital_recommendation", {})
    hosp_name = hosp.get("name", "Nearest Medical Facility")
    first_aid = med.get("recommended_action", "Maintain safety protocols.")
    shelter_name = sh.get("shelter_name", "Local High School Shelter")
    route = log.get("route_recommendation", "Direct Route")
    est = log.get("travel_estimate", "N/A")
    
    plan_text = (
        f"1. Emergency dispatched with priority: {prio}.\n"
        f"2. Local first responders instructed to administer first aid: {first_aid}\n"
        f"3. Injured individuals will be routed to {hosp_name} ({hosp.get('distance_km', 0.0)} km away) for treatment.\n"
        f"4. Displaced non-critical victims must evacuate to {shelter_name} ({sh.get('distance', 0.0)} km away).\n"
        f"5. Evacuation route: Use {route}. Estimated travel time is {est}."
    )
    return plan_text

def consolidate_node(state: CommandAgentState) -> CommandAgentState:
    """Node combining all sub-agent findings into the final command output."""
    req = state["request"]
    prio = state["severity_metrics"]["priority_level"]
    med = state["medical_output"] or {}
    sh = state["shelter_output"] or {}
    log = state["logistics_output"] or {}
    explain = state["explainability_output"] or {}
    
    fallback_plan = build_fallback_action_plan(state)
    
    final_res = {
        "priority_level": prio,
        "medical_recommendation": med,
        "shelter_recommendation": sh,
        "safe_route": log,
        "action_plan": fallback_plan,
        "explanation": explain.get("explanation", "No explanation available.")
    }
    
    # Try using Gemini LLM to construct a cohesive Action Plan
    if os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY"):
        try:
            llm = ChatGoogleGenerativeAI(
                model="gemini-1.5-flash",
                temperature=0.2
            )
            structured_llm = llm.with_structured_output(UnifiedResponse)
            chain = prompt | structured_llm
            
            response = chain.invoke({
                "request": json.dumps(req, indent=2),
                "severity_priority": prio,
                "medical_recommendation": json.dumps(med, indent=2),
                "shelter_recommendation": json.dumps(sh, indent=2),
                "safe_route": json.dumps(log, indent=2),
                "explanation": explain.get("explanation", "No explanation available.")
            })
            
            final_res = {
                "priority_level": response.priority_level,
                "medical_recommendation": response.medical_recommendation,
                "shelter_recommendation": response.shelter_recommendation,
                "safe_route": response.safe_route,
                "action_plan": response.action_plan,
                "explanation": response.explanation
            }
        except Exception:
            pass  # Fall back to structured response already defined
            
    return {
        "final_response": final_res
    }

# Define LangGraph StateGraph
builder = StateGraph(CommandAgentState)
builder.add_node("scoring", scoring_node)
builder.add_node("rescue", rescue_node)
builder.add_node("medical", medical_node)
builder.add_node("shelter", shelter_node)
builder.add_node("logistics", logistics_node)
builder.add_node("explainability", explainability_node)
builder.add_node("consolidate", consolidate_node)

builder.add_edge(START, "scoring")
builder.add_edge("scoring", "rescue")
builder.add_edge("rescue", "medical")
builder.add_edge("medical", "shelter")
builder.add_edge("shelter", "logistics")
builder.add_edge("logistics", "explainability")
builder.add_edge("explainability", "consolidate")
builder.add_edge("consolidate", END)

# Compile graph
command_agent_graph = builder.compile()

def run_command_agent(request_data: dict) -> dict:
    """
    Convenience entrypoint to execute the complete Command Agent workflow.
    """
    initial_state = {
        "request": request_data,
        "severity_metrics": None,
        "rescue_output": None,
        "medical_output": None,
        "shelter_output": None,
        "logistics_output": None,
        "explainability_output": None,
        "final_response": None
    }
    result = command_agent_graph.invoke(initial_state)
    return result.get("final_response")

DEMO_FLOW = [
    "Emergency appears",
    "Risk score generated",
    "Agents activated",
    "Hospital selected",
    "Shelter selected",
    "Route generated",
    "Command Agent creates action plan",
    "Explainability panel shows reasoning"
]


def get_demo_flow() -> list[str]:
    """Return the final demo flow used by the SentinelAI Command Agent."""
    return DEMO_FLOW
