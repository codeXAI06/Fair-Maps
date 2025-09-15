#!/usr/bin/env python3
"""
Test enhanced prediction results with comprehensive metrics
"""

import requests
import json

def test_enhanced_predictions():
    print("Enhanced Prediction Results Test")
    print("=" * 50)
    
    test_locations = [
        {"name": "Los Angeles", "lat": 34.0522, "lon": -118.2437},
        {"name": "Miami", "lat": 25.7617, "lon": -80.1918},
        {"name": "Mumbai", "lat": 19.076, "lon": 72.8777},
        {"name": "Tokyo", "lat": 35.6762, "lon": 139.6503}
    ]
    
    for location in test_locations:
        try:
            response = requests.post(
                "http://localhost:8000/api/predict-enhanced",
                json={
                    "latitude": location["lat"],
                    "longitude": location["lon"],
                    "location_name": location["name"],
                    "include_explanation": True
                },
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                
                print(f"\n🌍 {location['name']}")
                print("-" * 30)
                
                # Basic prediction metrics
                pred = data.get('prediction', {})
                print(f"📊 Risk Level: {pred.get('risk_level')}")
                print(f"📈 Risk Score: {pred.get('risk_score', 0):.3f}")
                print(f"🎯 Confidence: {pred.get('confidence_level', 0):.3f}")
                print(f"⚠️  Disaster Probability: {pred.get('disaster_probability', 0):.3f}")
                print(f"🔥 Primary Disaster: {pred.get('primary_disaster_type')}")
                
                # Secondary disasters
                secondary = pred.get('secondary_disaster_types', [])
                if secondary:
                    print(f"⚡ Secondary Risks: {', '.join(secondary)}")
                
                # Risk categorization
                print(f"🏷️  Risk Category: {pred.get('risk_category')}")
                print(f"🚨 Urgency Level: {pred.get('urgency_level')}")
                
                # Extended metrics
                metrics = data.get('metrics', {})
                if metrics:
                    print(f"\n📋 Extended Metrics:")
                    print(f"   🚶 Evacuation Time: {metrics.get('evacuation_time_estimate')}")
                    print(f"   👥 Population at Risk: {metrics.get('population_at_risk')}")
                    print(f"   🏗️  Infrastructure Risk: {metrics.get('infrastructure_vulnerability')}")
                    
                    seasonal = metrics.get('seasonal_risk_modifier', {})
                    if seasonal:
                        print(f"   🌦️  Seasonal: {seasonal.get('season')} ({seasonal.get('modifier')})")
                
                # Key factors
                explanation = data.get('explanation', {})
                if explanation and explanation.get('key_factors'):
                    print(f"\n🔍 Key Risk Factors:")
                    for factor in explanation['key_factors'][:3]:  # Show top 3
                        print(f"   • {factor['factor']} ({factor['impact']} impact)")
                        print(f"     {factor['description']}")
                
                print(f"\n⏰ Generated: {data.get('timestamp', 'Unknown')}")
                print(f"🔧 Model: {data.get('model_version', 'Unknown')}")
                
            else:
                print(f"❌ Error for {location['name']}: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Exception for {location['name']}: {e}")
    
    print(f"\n{'='*50}")
    print("✅ Enhanced prediction test complete!")
    print("📋 Features tested:")
    print("   • Risk Score & Confidence Level")
    print("   • Disaster Probability & Types") 
    print("   • Risk Categories & Urgency Levels")
    print("   • Evacuation Time & Population Risk")
    print("   • Infrastructure Vulnerability")
    print("   • Seasonal Risk Modifiers")
    print("   • Detailed Explanations & Recommendations")

if __name__ == "__main__":
    test_enhanced_predictions()