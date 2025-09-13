import requests
import os
from typing import Dict, Any, List, Tuple
import logging
import json

logger = logging.getLogger(__name__)

class RoutingService:
    def __init__(self):
        self.api_key = os.getenv("OPENROUTESERVICE_API_KEY")
        self.base_url = "https://api.openrouteservice.org/v2"
        
    def calculate_evacuation_route(
        self, 
        start_point: Tuple[float, float], 
        end_point: Tuple[float, float],
        avoid_areas: List[Tuple[float, float]] = None
    ) -> Dict[str, Any]:
        """Calculate optimal evacuation route between two points"""
        
        if not self.api_key:
            return self._get_mock_route(start_point, end_point)
        
        try:
            url = f"{self.base_url}/directions/driving-car"
            
            coordinates = [
                [start_point[1], start_point[0]],  # lon, lat format for ORS
                [end_point[1], end_point[0]]
            ]
            
            body = {
                "coordinates": coordinates,
                "format_out": "geojson",
                "instructions": True,
                "elevation": True
            }
            
            # Add avoidance areas if provided
            if avoid_areas:
                avoid_polygons = []
                for area in avoid_areas:
                    # Create a small polygon around each point to avoid
                    offset = 0.01  # roughly 1km
                    polygon = [
                        [area[1] - offset, area[0] - offset],
                        [area[1] + offset, area[0] - offset],
                        [area[1] + offset, area[0] + offset],
                        [area[1] - offset, area[0] + offset],
                        [area[1] - offset, area[0] - offset]
                    ]
                    avoid_polygons.append(polygon)
                
                body["options"] = {
                    "avoid_polygons": {
                        "type": "Polygon",
                        "coordinates": avoid_polygons
                    }
                }
            
            headers = {
                'Accept': 'application/json, application/geo+json, application/gpx+xml, img/png; charset=utf-8',
                'Authorization': self.api_key,
                'Content-Type': 'application/json; charset=utf-8'
            }
            
            response = requests.post(url, json=body, headers=headers)
            response.raise_for_status()
            data = response.json()
            
            if 'features' in data and len(data['features']) > 0:
                route_feature = data['features'][0]
                properties = route_feature['properties']
                segments = properties.get('segments', [])
                
                route_info = {
                    'route_id': f"route_{hash(str(start_point + end_point))}",
                    'start_point': start_point,
                    'end_point': end_point,
                    'distance_km': properties.get('summary', {}).get('distance', 0) / 1000,
                    'duration_minutes': properties.get('summary', {}).get('duration', 0) / 60,
                    'geometry': route_feature['geometry'],
                    'instructions': self._extract_instructions(segments),
                    'elevation_profile': self._extract_elevation(route_feature),
                    'safety_score': self._calculate_safety_score(properties),
                    'estimated_capacity': 1000,  # Default capacity
                    'current_load': 0,
                    'status': 'available',
                    'alternative_routes': []
                }
                
                return route_info
            
        except Exception as e:
            logger.error(f"Error calculating route: {e}")
            return self._get_mock_route(start_point, end_point)
    
    def find_safe_zones(
        self, 
        center_point: Tuple[float, float], 
        radius_km: float = 10
    ) -> List[Dict[str, Any]]:
        """Find safe zones (hospitals, shelters, etc.) within radius"""
        
        if not self.api_key:
            return self._get_mock_safe_zones(center_point, radius_km)
        
        try:
            # Search for hospitals, fire stations, police stations
            safe_zone_types = ['hospital', 'fire_station', 'police']
            all_safe_zones = []
            
            for zone_type in safe_zone_types:
                url = f"{self.base_url}/pois"
                
                params = {
                    'request': 'pois',
                    'geojson': json.dumps({
                        'type': 'Point',
                        'coordinates': [center_point[1], center_point[0]]
                    }),
                    'buffer': radius_km * 1000,  # Convert to meters
                    'filter_category_ids': self._get_category_id(zone_type),
                    'limit': 50
                }
                
                headers = {
                    'Accept': 'application/json',
                    'Authorization': self.api_key
                }
                
                response = requests.get(url, params=params, headers=headers)
                response.raise_for_status()
                data = response.json()
                
                if 'features' in data:
                    for feature in data['features']:
                        coords = feature['geometry']['coordinates']
                        properties = feature['properties']
                        
                        safe_zone = {
                            'zone_id': f"{zone_type}_{properties.get('osm_id', hash(str(coords)))}",
                            'name': properties.get('name', f'{zone_type.title()} Facility'),
                            'zone_type': zone_type,
                            'latitude': coords[1],
                            'longitude': coords[0],
                            'capacity': self._estimate_capacity(zone_type),
                            'current_occupancy': 0,
                            'resources_available': self._get_resources(zone_type),
                            'contact_info': properties.get('phone', 'N/A'),
                            'accessibility_features': ['wheelchair_accessible'],
                            'status': 'operational'
                        }
                        all_safe_zones.append(safe_zone)
            
            return all_safe_zones[:20]  # Limit results
            
        except Exception as e:
            logger.error(f"Error finding safe zones: {e}")
            return self._get_mock_safe_zones(center_point, radius_km)
    
    def calculate_population_routes(
        self, 
        population_center: Tuple[float, float],
        safe_zones: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Calculate routes from population center to multiple safe zones"""
        
        routes = []
        for safe_zone in safe_zones[:5]:  # Limit to top 5 safe zones
            safe_zone_point = (safe_zone['latitude'], safe_zone['longitude'])
            route = self.calculate_evacuation_route(population_center, safe_zone_point)
            
            if route:
                route['destination_safe_zone'] = safe_zone['zone_id']
                route['destination_name'] = safe_zone['name']
                route['destination_capacity'] = safe_zone['capacity']
                routes.append(route)
        
        # Sort by combination of distance and safety score
        routes.sort(key=lambda r: r['distance_km'] * (2 - r['safety_score']))
        return routes
    
    def _extract_instructions(self, segments: List[Dict]) -> List[str]:
        """Extract turn-by-turn instructions from route segments"""
        instructions = []
        for segment in segments:
            if 'steps' in segment:
                for step in segment['steps']:
                    if 'instruction' in step:
                        instructions.append(step['instruction'])
        return instructions
    
    def _extract_elevation(self, route_feature: Dict) -> List[Tuple[float, float]]:
        """Extract elevation profile from route"""
        elevation_data = []
        if 'geometry' in route_feature and 'coordinates' in route_feature['geometry']:
            coords = route_feature['geometry']['coordinates']
            distance = 0
            
            for i, coord in enumerate(coords):
                if len(coord) >= 3:  # Has elevation data
                    elevation_data.append((distance, coord[2]))
                distance += 0.1  # Approximate distance increment
        
        return elevation_data
    
    def _calculate_safety_score(self, properties: Dict) -> float:
        """Calculate safety score for route (0-1, higher is safer)"""
        base_score = 0.8
        
        # Adjust based on route properties
        if 'warnings' in properties:
            base_score -= len(properties['warnings']) * 0.1
        
        # Prefer shorter routes for evacuation
        distance = properties.get('summary', {}).get('distance', 0)
        if distance > 50000:  # > 50km
            base_score -= 0.2
        
        return max(0.1, min(1.0, base_score))
    
    def _get_category_id(self, zone_type: str) -> str:
        """Get OpenRouteService category ID for different zone types"""
        categories = {
            'hospital': '120',
            'fire_station': '180',
            'police': '180'
        }
        return categories.get(zone_type, '120')
    
    def _estimate_capacity(self, zone_type: str) -> int:
        """Estimate capacity for different zone types"""
        capacities = {
            'hospital': 500,
            'fire_station': 100,
            'police': 200,
            'school': 1000,
            'community_center': 300
        }
        return capacities.get(zone_type, 100)
    
    def _get_resources(self, zone_type: str) -> List[str]:
        """Get available resources for different zone types"""
        resources = {
            'hospital': ['medical_care', 'emergency_services', 'food', 'water'],
            'fire_station': ['rescue_equipment', 'first_aid', 'emergency_services'],
            'police': ['security', 'communication', 'emergency_services'],
            'school': ['shelter', 'food', 'water', 'communication'],
            'community_center': ['shelter', 'food', 'water']
        }
        return resources.get(zone_type, ['shelter'])
    
    def _get_mock_route(
        self, 
        start_point: Tuple[float, float], 
        end_point: Tuple[float, float]
    ) -> Dict[str, Any]:
        """Generate mock route data for demonstration"""
        
        # Calculate approximate distance using Haversine formula
        import math
        
        lat1, lon1 = math.radians(start_point[0]), math.radians(start_point[1])
        lat2, lon2 = math.radians(end_point[0]), math.radians(end_point[1])
        
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        distance_km = 6371 * c  # Earth's radius in km
        
        return {
            'route_id': f"mock_route_{hash(str(start_point + end_point))}",
            'start_point': start_point,
            'end_point': end_point,
            'distance_km': distance_km,
            'duration_minutes': distance_km * 2,  # Assume 30 km/h average speed
            'geometry': {
                'type': 'LineString',
                'coordinates': [
                    [start_point[1], start_point[0]],
                    [end_point[1], end_point[0]]
                ]
            },
            'instructions': [
                'Head towards destination',
                f'Continue for {distance_km:.1f} km',
                'Arrive at destination'
            ],
            'elevation_profile': [(0, 100), (distance_km/2, 150), (distance_km, 120)],
            'safety_score': 0.8,
            'estimated_capacity': 1000,
            'current_load': 0,
            'status': 'available',
            'alternative_routes': []
        }
    
    def _get_mock_safe_zones(
        self, 
        center_point: Tuple[float, float], 
        radius_km: float
    ) -> List[Dict[str, Any]]:
        """Generate mock safe zones for demonstration"""
        
        safe_zones = []
        zone_types = ['hospital', 'fire_station', 'police', 'school']
        
        for i, zone_type in enumerate(zone_types):
            # Generate points around the center
            import math
            angle = (i * 90) * math.pi / 180  # 90 degrees apart
            offset = radius_km * 0.5 / 111  # Convert km to approximate degrees
            
            lat = center_point[0] + offset * math.cos(angle)
            lon = center_point[1] + offset * math.sin(angle)
            
            safe_zone = {
                'zone_id': f"mock_{zone_type}_{i}",
                'name': f'{zone_type.replace("_", " ").title()} {i+1}',
                'zone_type': zone_type,
                'latitude': lat,
                'longitude': lon,
                'capacity': self._estimate_capacity(zone_type),
                'current_occupancy': 0,
                'resources_available': self._get_resources(zone_type),
                'contact_info': f'+1-555-{1000+i:04d}',
                'accessibility_features': ['wheelchair_accessible'],
                'status': 'operational'
            }
            safe_zones.append(safe_zone)
        
        return safe_zones
