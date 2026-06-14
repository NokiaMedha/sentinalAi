import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from agents.scoring_engine import calculate_risk_score


def main():
    print("==================================================")
    print("Starting SentinelAI Scoring Engine validation test")
    print("==================================================")

    sample = {
        "severity": "high",
        "people_count": 4,
        "elderly_present": True,
        "medical_emergency": True,
    }

    result = calculate_risk_score(
        severity=sample["severity"],
        people_count=sample["people_count"],
        elderly_present=sample["elderly_present"],
        medical_emergency=sample["medical_emergency"],
    )

    print("Input:", sample)
    print("Output:", result)

    assert result["score"] == 100, "Expected total risk score to be 100 for the sample input"
    assert result["breakdown"]["severity"] == 40
    assert result["breakdown"]["people_count"] == 20
    assert result["breakdown"]["elderly_present"] == 20
    assert result["breakdown"]["medical_emergency"] == 20

    print("\n-> Scoring Engine validation PASSED successfully!")
    print("==================================================")


if __name__ == "__main__":
    main()
