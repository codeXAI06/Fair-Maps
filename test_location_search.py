#!/usr/bin/env python3
"""
Test the enhanced location search functionality
"""

import requests
import json

# Test various location types
test_locations = [
    # Exact matches
    "tokyo",
    "mumbai", 
    "new york",
    
    # Major cities not in original list
    "paris",
    "berlin",
    "sydney",
    "toronto", 
    "sao paulo",
    "cairo",
    
    # Partial matches
    "los",
    "san",
    "bang",
    
    # Country-based estimation
    "some city in germany",
    "random place in india", 
    "anywhere in australia",
    
    # US state-based
    "somewhere in california",
    "location in texas",
    
    # Completely unknown
    "made up city",
    "fictional place"
]

def test_location_search():
    print("Enhanced Location Search Test")
    print("=" * 50)
    
    for location in test_locations:
        try:
            response = requests.post(
                "http://localhost:8000/api/search-location",
                json={"query": location},
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                locations = data.get('locations', [])
                
                print(f"\n🔍 Query: '{location}'")
                
                if locations:
                    for i, loc in enumerate(locations[:3]):  # Show top 3 results
                        estimated = " (ESTIMATED)" if loc.get('estimated') else ""
                        print(f"  {i+1}. {loc['name']}")
                        print(f"     📍 {loc['lat']:.4f}, {loc['lon']:.4f}{estimated}")
                        print(f"     🌍 {loc.get('country', 'Unknown')}")
                else:
                    print("  ❌ No results found")
                    
            else:
                print(f"  ❌ API Error: {response.status_code}")
                
        except Exception as e:
            print(f"  ❌ Error: {e}")
    
    print(f"\n{'='*50}")
    print("Test completed! Try these locations in the frontend:")
    print("✅ Major cities: Paris, Berlin, Sydney, Toronto")
    print("✅ Country estimation: 'city in germany', 'place in australia'") 
    print("✅ State estimation: 'somewhere in california'")
    print("✅ Unknown places: Any made-up location")

if __name__ == "__main__":
    test_location_search()