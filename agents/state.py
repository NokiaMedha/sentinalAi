from typing import TypedDict, Optional, Dict, Any

class RescueAgentState(TypedDict):
    """
    State representing the data flow in the Rescue Agent graph.
    """
    # The input emergency request data
    request: Dict[str, Any]
    
    # Analysis outputs filled by the agent
    analysis: Optional[str]          # Detail justification/reasoning
    urgency_level: Optional[str]     # Description of the urgency level determined
    assigned_priority: Optional[str] # One of: 'Low', 'Medium', 'High', 'Critical'
    
    # Full parsed JSON dictionary result
    agent_output: Optional[Dict[str, Any]]

class MedicalAgentState(TypedDict):
    """
    State representing the data flow in the Medical Agent graph.
    """
    # The input emergency request data
    request: Dict[str, Any]
    
    # Needs analysis outputs
    injury_analysis: Optional[str]
    required_care: Optional[str]
    required_specialties: Optional[list]
    medical_priority: Optional[str]
    recommended_action: Optional[str]
    
    # Recommended hospital output
    hospital_recommendation: Optional[Dict[str, Any]]
    
    # Full parsed JSON result
    agent_output: Optional[Dict[str, Any]]


class ShelterAgentState(TypedDict):
    """
    State representing the data flow in the Shelter Agent graph.
    """
    # The input emergency request data (containing location coordinates)
    request: Dict[str, Any]
    
    # Processed candidate shelters with calculated distance and available capacity
    candidates: Optional[list]
    
    # Recommended shelter output details: shelter_name, distance, available_capacity
    recommended_shelter: Optional[Dict[str, Any]]


class LogisticsAgentState(TypedDict):
    """
    State representing the data flow in the Logistics Agent graph.
    """
    # Input request data (containing start/end locations or coordinates)
    request: Dict[str, Any]
    
    # Loaded flood zones from data/flood_zones.json
    flood_zones: Optional[list]
    
    # Loaded shelter data from data/shelters.json
    shelter_data: Optional[list]
    
    # Final output containing route recommendation, risk score, and travel estimate: route_recommendation, risk_score, travel_estimate
    route_recommendation: Optional[Dict[str, Any]]


class ExplainabilityAgentState(TypedDict):
    """
    State representing the data flow in the Explainability Agent graph.
    """
    request: Dict[str, Any]
    severity_metrics: Optional[Dict[str, Any]]
    explanation_output: Optional[Dict[str, Any]]


class CommandAgentState(TypedDict):
    """
    State representing the data flow in the unified Command Agent workflow graph.
    """
    # The input emergency request data
    request: Dict[str, Any]
    
    # Deterministic severity metrics
    severity_metrics: Optional[Dict[str, Any]]
    
    # Sub-agent output objects
    rescue_output: Optional[Dict[str, Any]]
    medical_output: Optional[Dict[str, Any]]
    shelter_output: Optional[Dict[str, Any]]
    logistics_output: Optional[Dict[str, Any]]
    explainability_output: Optional[Dict[str, Any]]
    
    # Unified final response
    final_response: Optional[Dict[str, Any]]



