#!/usr/bin/env python3
"""
Test script for enhanced API functionality
"""

import requests
import json

# Test configuration
API_BASE_URL = "http://localhost:8000/api"

def test_location_search():
    """Test location search functionality"""
    print("Testing location search...")
    
    test_cases = [
        "new york",
        "mumbai",
        "tokyo",
        "london"
    ]
    
    for query in test_cases:
        try:
            response = requests.post(
                f"{API_BASE_URL}/search-location",
                json={"query": query},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✓ Search for '{query}': Found {len(data.get('locations', []))} results")
                if data.get('locations'):
                    first_result = data['locations'][0]
                    print(f"  First result: {first_result['name']} ({first_result['lat']}, {first_result['lon']})")
            else:
                print(f"✗ Search for '{query}' failed: {response.status_code}")
                
        except Exception as e:
            print(f"✗ Error searching for '{query}': {e}")
    
    print()

def test_enhanced_prediction():
    """Test enhanced prediction functionality"""
    print("Testing enhanced predictions...")
    
    test_locations = [
        {"name": "Los Angeles", "lat": 34.0522, "lon": -118.2437},
        {"name": "Miami", "lat": 25.7617, "lon": -80.1918},
        {"name": "Mumbai", "lat": 19.076, "lon": 72.8777}
    ]
    
    for location in test_locations:
        try:
            response = requests.post(
                f"{API_BASE_URL}/predict-enhanced",
                json={
                    "latitude": location["lat"],
                    "longitude": location["lon"],
                    "location_name": location["name"]
                },
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✓ Prediction for {location['name']}:")
                print(f"  Risk Level: {data.get('risk_level')}")
                print(f"  Risk Score: {data.get('risk_score', 0):.2f}")
                print(f"  Disaster Type: {data.get('likely_disaster_type')}")
                
                if data.get('explanation'):
                    explanation = data['explanation']
                    print(f"  Key Factors: {len(explanation.get('key_factors', []))}")
                    print(f"  Recommendations: {len(explanation.get('recommendations', []))}")
                    if explanation.get('regional_context'):
                        print(f"  Region: {explanation['regional_context'].get('region')}")
                
            else:
                print(f"✗ Prediction for {location['name']} failed: {response.status_code}")
                
        except Exception as e:
            print(f"✗ Error predicting for {location['name']}: {e}")
    
    print()

def main():
    """Run all tests"""
    print("Enhanced API Test Suite")
    print("=" * 50)
    
    # Test if API is running
    try:
        response = requests.get(f"{API_BASE_URL.replace('/api', '')}/", timeout=5)
        if response.status_code == 200:
            print("✓ API server is running")
        else:
            print("✗ API server responded with error")
            return
    except Exception as e:
        print(f"✗ Cannot connect to API server: {e}")
        print("Make sure the API server is running on http://localhost:8000")
        return
    
    print()
    
    # Run tests
    test_location_search()
    test_enhanced_prediction()
    
    print("Test suite completed!")

if __name__ == "__main__":
    main()