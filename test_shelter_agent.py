import sys
import os
import json

# Ensure parent directory is in python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from agents.shelter_agent import run_shelter_agent

def main():
    print("==================================================")
    print("Starting SentinelAI Shelter Agent validation test")
    print("==================================================")
    
    # Test Case 1: Location close to Houston Central High School Shelter (SH-001)
    # SH-001 location: 29.771234, -95.356789
    request_1 = {
        "id": "REQ-SHELTER-001",
        "location": {
            "latitude": 29.772,
            "longitude": -95.357,
            "address": "Near Heights Blvd, Houston, TX"
        }
    }
    
    # Test Case 2: Location close to NRG Center Mega-Shelter (SH-003)
    # SH-003 location: 29.684512, -95.408765
    request_2 = {
        "id": "REQ-SHELTER-002",
        "location": {
            "latitude": 29.685,
            "longitude": -95.409,
            "address": "Near NRG Park, Houston, TX"
        }
    }

    # Test Case 3: Flat dictionary structure with flat latitude/longitude
    request_3 = {
        "id": "REQ-SHELTER-003",
        "latitude": 29.734561,
        "longitude": -95.491234
    }
    
    # Run Test Cases
    for i, req in enumerate([request_1, request_2, request_3], start=1):
        print(f"\nEvaluating Request {i}...")
        print(f"Input request: {json.dumps(req, indent=2)}")
        
        try:
            result = run_shelter_agent(req)
            print("Output JSON:")
            print(json.dumps(result, indent=2))
            
            # Validation assertions/checks
            assert result is not None, "Result should not be None"
            assert "shelter_name" in result, "Result must contain 'shelter_name'"
            assert "distance" in result, "Result must contain 'distance'"
            assert "available_capacity" in result, "Result must contain 'available_capacity'"
            
            assert isinstance(result["shelter_name"], str), "'shelter_name' must be a string"
            assert isinstance(result["distance"], (int, float)), "'distance' must be a number"
            assert isinstance(result["available_capacity"], int), "'available_capacity' must be an integer"
            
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
