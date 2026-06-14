import sys
import os
import json

# Ensure parent directory is in python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from agents.logistics_agent import run_logistics_agent

def main():
    print("==================================================")
    print("Starting SentinelAI Logistics Agent validation test")
    print("==================================================")
    
    # Test Case 1: Route from West Houston to Central Houston
    # Direct line passes through Buffalo Bayou Drainage Basin (extreme risk zone)
    # Expected: Safety score logic avoids direct highway route or penalizes it.
    request_1 = {
        "id": "REQ-LOG-001",
        "start_location": {
            "latitude": 29.761524,
            "longitude": -95.461298,
            "address": "Westheimer Rd at Loop 610, Houston, TX"
        },
        "end_location": {
            "latitude": 29.752143,
            "longitude": -95.358912,
            "address": "George R. Brown Convention Center, Houston, TX"
        }
    }
    
    # Test Case 2: Flat dictionary coordinate input structure
    request_2 = {
        "id": "REQ-LOG-002",
        "start_latitude": 29.821234,
        "start_longitude": -95.451234,
        "destination_latitude": 29.771234,
        "destination_longitude": -95.356789
    }
    
    # Run tests
    for i, req in enumerate([request_1, request_2], start=1):
        print(f"\nEvaluating Request {i}...")
        print(f"Input request: {json.dumps(req, indent=2)}")
        
        try:
            result = run_logistics_agent(req)
            print("Output JSON:")
            print(json.dumps(result, indent=2))
            
            # Validation assertions
            assert result is not None, "Result should not be None"
            assert "route_recommendation" in result, "Result must contain 'route_recommendation'"
            assert "risk_score" in result, "Result must contain 'risk_score'"
            assert "travel_estimate" in result, "Result must contain 'travel_estimate'"
            
            assert isinstance(result["route_recommendation"], str), "'route_recommendation' must be a string"
            assert isinstance(result["risk_score"], (int, float)), "'risk_score' must be a number"
            assert isinstance(result["travel_estimate"], str), "'travel_estimate' must be a string"
            
            print(f"-> Request {i} validation PASSED")
            
        except Exception as e:
            print(f"-> Request {i} validation FAILED: {str(e)}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
            
    print("\n==================================================")
    print("Validation Test Complete")
    print("==================================================")

if __name__ == "__main__":
    main()
