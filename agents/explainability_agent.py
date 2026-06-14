import os
from typing import Dict, Any
from langgraph.graph import StateGraph, START, END
from agents.state import ExplainabilityAgentState


def build_explanation(request_data: dict, severity_metrics: dict) -> Dict[str, Any]:
    """Generate a human-readable explanation for why the request was prioritized."""
    reasons = []
    severity = request_data.get('severity', 'low').lower()

    if request_data.get('elderly_present'):
        reasons.append('Elderly individual present')
    if request_data.get('medical_emergency'):
        reasons.append('Active medical emergency')
    if severity in ('critical', 'high'):
        reasons.append('Severity level assessed as high')
    if request_data.get('people_count', 0) >= 5:
        reasons.append('Large group of people affected')
    if severity_metrics.get('in_flood_zone'):
        reasons.append('Area is inside an active flood zone')

    if not reasons:
        reasons.append('Priority was driven by situational risk factors and emergency severity')

    priority = severity_metrics.get('priority_level', 'High')
    response_window = 'Recommended rescue within 15 minutes.' if priority in ('Critical', 'High') else 'Recommended response within 30 minutes.'

    explanation_text = (
        f"This request was marked {priority} because:\n"
        + '\n'.join(f"- {reason}" for reason in reasons)
        + f"\n{response_window}"
    )

    return {
        'explanation': explanation_text,
        'reasons': reasons,
        'recommended_response_window': response_window,
    }


def explain_request_node(state: ExplainabilityAgentState) -> ExplainabilityAgentState:
    request_data = state['request']
    severity_metrics = state['severity_metrics'] or {}

    explanation = build_explanation(request_data, severity_metrics)
    return {
        'request': request_data,
        'severity_metrics': severity_metrics,
        'explanation_output': explanation,
    }


builder = StateGraph(ExplainabilityAgentState)
builder.add_node('explain_request', explain_request_node)
builder.add_edge(START, 'explain_request')
builder.add_edge('explain_request', END)

explainability_agent_graph = builder.compile()


def run_explainability_agent(request_data: dict, severity_metrics: dict) -> dict:
    initial_state = {
        'request': request_data,
        'severity_metrics': severity_metrics,
        'explanation_output': None,
    }
    result = explainability_agent_graph.invoke(initial_state)
    return result.get('explanation_output', {})
