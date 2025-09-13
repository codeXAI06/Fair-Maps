import requests
import os
from datetime import datetime
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)

class WeatherService:
    def __init__(self):
        self.api_key = os.getenv("OPENWEATHER_API_KEY")
        self.base_url = "https://api.openweathermap.org/data/2.5"
        
    def get_current_weather(self, lat: float, lon: float) -> Dict[str, Any]:
        """Get current weather data for a location"""
        if not self.api_key:
            return self._get_mock_weather_data(lat, lon)
        
        try:
            url = f"{self.base_url}/weather"
            params = {
                'lat': lat,
                'lon': lon,
                'appid': self.api_key,
                'units': 'metric'
            }
            
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            return {
                'latitude': lat,
                'longitude': lon,
                'temperature': data['main']['temp'],
                'humidity': data['main']['humidity'],
                'pressure': data['main']['pressure'],
                'wind_speed': data.get('wind', {}).get('speed', 0),
                'wind_direction': data.get('wind', {}).get('deg', 0),
                'weather_condition': data['weather'][0]['main'],
                'description': data['weather'][0]['description'],
                'visibility': data.get('visibility', 10000) / 1000,  # Convert to km
                'uv_index': 0,  # Would need separate UV API call
                'timestamp': datetime.utcnow()
            }
            
        except Exception as e:
            logger.error(f"Error fetching weather data: {e}")
            return self._get_mock_weather_data(lat, lon)
    
    def get_weather_alerts(self, lat: float, lon: float) -> List[Dict[str, Any]]:
        """Get weather alerts for a location"""
        if not self.api_key:
            return self._get_mock_alerts(lat, lon)
        
        try:
            url = f"{self.base_url}/onecall"
            params = {
                'lat': lat,
                'lon': lon,
                'appid': self.api_key,
                'exclude': 'minutely,hourly,daily'
            }
            
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            alerts = []
            if 'alerts' in data:
                for alert in data['alerts']:
                    severity = self._determine_alert_severity(alert)
                    disaster_type = self._determine_disaster_type(alert)
                    
                    alerts.append({
                        'event': alert['event'],
                        'description': alert['description'],
                        'severity': severity,
                        'disaster_type': disaster_type,
                        'start_time': datetime.fromtimestamp(alert['start']),
                        'end_time': datetime.fromtimestamp(alert['end']),
                        'sender_name': alert.get('sender_name', 'Weather Service'),
                        'source': 'weather_api'
                    })
            
            return alerts
            
        except Exception as e:
            logger.error(f"Error fetching weather alerts: {e}")
            return self._get_mock_alerts(lat, lon)
    
    def analyze_disaster_risk(self, weather_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze disaster risk based on weather conditions"""
        risk_factors = {
            'flood_risk': 0,
            'wildfire_risk': 0,
            'storm_risk': 0,
            'overall_risk': 'low'
        }
        
        # Flood risk analysis
        if weather_data['weather_condition'] in ['Rain', 'Thunderstorm']:
            risk_factors['flood_risk'] = min(80, weather_data['humidity'] + 20)
        
        # Wildfire risk analysis
        if weather_data['temperature'] > 30 and weather_data['humidity'] < 30:
            risk_factors['wildfire_risk'] = min(90, 
                (weather_data['temperature'] - 20) * 2 + 
                (100 - weather_data['humidity'])
            )
        
        # Storm risk analysis
        if weather_data['wind_speed'] > 15 or weather_data['weather_condition'] == 'Thunderstorm':
            risk_factors['storm_risk'] = min(85, weather_data['wind_speed'] * 3)
        
        # Overall risk assessment
        max_risk = max(risk_factors['flood_risk'], risk_factors['wildfire_risk'], risk_factors['storm_risk'])
        if max_risk > 70:
            risk_factors['overall_risk'] = 'high'
        elif max_risk > 40:
            risk_factors['overall_risk'] = 'medium'
        else:
            risk_factors['overall_risk'] = 'low'
        
        return risk_factors
    
    def _determine_alert_severity(self, alert: Dict) -> str:
        """Determine severity from weather alert"""
        event = alert['event'].lower()
        description = alert['description'].lower()
        
        if any(word in event or word in description for word in ['extreme', 'severe', 'major', 'emergency']):
            return 'high'
        elif any(word in event or word in description for word in ['moderate', 'warning']):
            return 'medium'
        else:
            return 'low'
    
    def _determine_disaster_type(self, alert: Dict) -> str:
        """Determine disaster type from weather alert"""
        event = alert['event'].lower()
        
        disaster_mapping = {
            'flood': ['flood', 'flooding', 'flash flood'],
            'hurricane': ['hurricane', 'tropical storm', 'typhoon'],
            'tornado': ['tornado', 'funnel cloud'],
            'wildfire': ['fire weather', 'red flag'],
            'blizzard': ['blizzard', 'winter storm', 'ice storm'],
            'thunderstorm': ['thunderstorm', 'severe weather']
        }
        
        for disaster_type, keywords in disaster_mapping.items():
            if any(keyword in event for keyword in keywords):
                return disaster_type
        
        return 'weather_alert'
    
    def _get_mock_weather_data(self, lat: float, lon: float) -> Dict[str, Any]:
        """Return mock weather data for demonstration"""
        # Generate realistic weather based on location
        base_temp = 20 + (abs(lat) / 90) * 15  # Warmer near equator
        
        return {
            'latitude': lat,
            'longitude': lon,
            'temperature': base_temp + (hash(str(lat + lon)) % 20 - 10),
            'humidity': 50 + (hash(str(lat * lon)) % 40),
            'pressure': 1013 + (hash(str(lat - lon)) % 20 - 10),
            'wind_speed': abs(hash(str(lat)) % 20),
            'wind_direction': abs(hash(str(lon)) % 360),
            'weather_condition': 'Clear',
            'description': 'clear sky',
            'visibility': 10.0,
            'uv_index': 5.0,
            'timestamp': datetime.utcnow()
        }
    
    def _get_mock_alerts(self, lat: float, lon: float) -> List[Dict[str, Any]]:
        """Return mock weather alerts for demonstration"""
        mock_alerts = []
        
        # Generate location-based mock alerts
        if 30 <= lat <= 50:  # Temperate regions
            mock_alerts.append({
                'event': 'Severe Thunderstorm Warning',
                'description': 'Severe thunderstorms with heavy rain and strong winds expected',
                'severity': 'medium',
                'disaster_type': 'thunderstorm',
                'start_time': datetime.utcnow(),
                'end_time': datetime.utcnow(),
                'sender_name': 'Mock Weather Service',
                'source': 'weather_api_mock'
            })
        
        if abs(lat) < 30:  # Tropical regions
            mock_alerts.append({
                'event': 'Tropical Storm Watch',
                'description': 'Tropical storm conditions possible within 48 hours',
                'severity': 'high',
                'disaster_type': 'hurricane',
                'start_time': datetime.utcnow(),
                'end_time': datetime.utcnow(),
                'sender_name': 'Mock Weather Service',
                'source': 'weather_api_mock'
            })
        
        return mock_alerts
