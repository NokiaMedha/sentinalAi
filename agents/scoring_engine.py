from typing import Dict, Any

SEVERITY_WEIGHTS = {
    "critical": 50,
    "high": 40,
    "medium": 25,
    "low": 10,
}

def calculate_risk_score(
    severity: str,
    people_count: int,
    elderly_present: bool,
    medical_emergency: bool,
) -> Dict[str, Any]:
    """
    Calculate a deterministic disaster risk score in the range 0-100.

    Scoring formula:
    - severity: base risk component.
      * critical -> 50
    * high -> 40
    * medium -> 25
    * low -> 10
    - medical_emergency: +20 if true.
    - elderly_present: +20 if true.
    - people_count: up to +20.
      * 5 points per person when people_count is 1-3
      * capped at 20 for 4 or more people

    Example:
    severity high = 40
    elderly_present True = 20
    medical_emergency True = 20
    people_count 4 = 20
    Total = 100
    """
    severity_key = (severity or "").strip().lower()
    severity_score = SEVERITY_WEIGHTS.get(severity_key, SEVERITY_WEIGHTS["low"])

    people_score = 0
    if people_count and people_count > 0:
        people_score = min(20, int(people_count) * 5)

    elderly_score = 20 if elderly_present else 0
    medical_score = 20 if medical_emergency else 0

    total_score = severity_score + people_score + elderly_score + medical_score
    total_score = min(100, max(0, total_score))

    return {
        "score": total_score,
        "breakdown": {
            "severity": severity_score,
            "people_count": people_score,
            "elderly_present": elderly_score,
            "medical_emergency": medical_score,
        },
        "formula": (
            "severity_weight + people_weight + elderly_weight + medical_weight",
            {
                "severity_weight": severity_score,
                "people_weight": people_score,
                "elderly_weight": elderly_score,
                "medical_weight": medical_score,
            },
        ),
    }


def calculate_risk_score_from_request(request_data: Dict[str, Any]) -> Dict[str, Any]:
    """Convenience wrapper for request dictionaries."""
    return calculate_risk_score(
        severity=request_data.get("severity", "low"),
        people_count=request_data.get("people_count", 0) or 0,
        elderly_present=bool(request_data.get("elderly_present", False)),
        medical_emergency=bool(request_data.get("medical_emergency", False)),
    )
