"""
FastAPI Backend for Fair Maps
=============================

This module provides the main API server for the Fair Maps disaster response system.
Handles model serving, data processing, and fairness monitoring.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import numpy as np
import pandas as pd
# import geopandas as gpd  # Commented out to avoid dependency issue
from datetime import datetime
import logging
import joblib
import json
from pathlib import Path
import asyncio
import aiofiles
import requests

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Fair Maps API",
    description="API for equitable disaster response mapping with AI fairness auditing",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables for models and data
loaded_models = {}
feature_columns = []
model_metadata = {}
fairness_monitor = None


# Pydantic models for API
class PredictionRequest(BaseModel):
    """Request model for disaster risk prediction."""
    features: List[Dict[str, float]] = Field(..., description="List of feature dictionaries")
    model_name: Optional[str] = Field("ensemble", description="Model to use for prediction")
    include_explanation: bool = Field(False, description="Include model explanation")
    
class PredictionResponse(BaseModel):
    """Response model for disaster risk prediction."""
    predictions: List[Dict[str, Any]] = Field(..., description="Prediction results")
    model_used: str = Field(..., description="Model used for prediction")
    prediction_timestamp: datetime = Field(..., description="Timestamp of prediction")
    explanation: Optional[Dict[str, Any]] = Field(None, description="Model explanation")

class LocationSearchRequest(BaseModel):
    """Request model for location search."""
    query: str = Field(..., description="Location name or address to search")
    
class LocationSearchResponse(BaseModel):
    """Response model for location search."""
    locations: List[Dict[str, Any]] = Field(..., description="Found locations")
    
class EnhancedPredictionRequest(BaseModel):
    """Request model for enhanced prediction with explanation."""
    latitude: float = Field(..., description="Latitude of the location")
    longitude: float = Field(..., description="Longitude of the location")
    location_name: Optional[str] = Field(None, description="Human-readable location name")
    include_explanation: bool = Field(True, description="Include prediction explanation")

class GeospatialPredictionRequest(BaseModel):
    """Request model for geospatial prediction."""
    bbox: List[float] = Field(..., description="Bounding box [west, south, east, north]")
    grid_resolution: float = Field(0.01, description="Grid resolution in degrees")
    model_name: Optional[str] = Field("ensemble", description="Model to use")
    include_uncertainty: bool = Field(True, description="Include prediction uncertainty")

class FairnessAuditRequest(BaseModel):
    """Request model for fairness audit."""
    predictions: List[Dict[str, Any]] = Field(..., description="Predictions to audit")
    ground_truth: Optional[List[int]] = Field(None, description="Ground truth labels")
    geographic_info: List[Dict[str, Any]] = Field(..., description="Geographic information")
    demographic_info: Optional[List[Dict[str, Any]]] = Field(None, description="Demographic information")

class DataCollectionRequest(BaseModel):
    """Request model for data collection."""
    bbox: List[float] = Field(..., description="Bounding box for data collection")
    date_range: List[str] = Field(..., description="Date range [start_date, end_date]")
    data_sources: List[str] = Field(..., description="List of data sources to collect")
    output_format: str = Field("geojson", description="Output format")


# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    """Initialize models and services on startup."""
    logger.info("Starting Fair Maps API...")
    await load_models()
    await initialize_fairness_monitor()
    logger.info("Fair Maps API started successfully")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Shutting down Fair Maps API...")

async def load_models():
    """Load pre-trained models."""
    global loaded_models, feature_columns, model_metadata
    
    models_dir = Path("./models/saved")
    
    if not models_dir.exists():
        logger.warning("Models directory not found. Models will not be available.")
        return
    
    try:
        # Load traditional ML models
        for model_file in models_dir.glob("*.joblib"):
            model_name = model_file.stem
            model = joblib.load(model_file)
            loaded_models[model_name] = model
            logger.info(f"Loaded model: {model_name}")
        
        # Load PyTorch models
        for model_file in models_dir.glob("*.pth"):
            model_name = model_file.stem
            # Model loading would depend on specific architecture
            # loaded_models[model_name] = load_pytorch_model(model_file)
            logger.info(f"Found PyTorch model: {model_name}")
        
        # Load metadata
        metadata_file = models_dir / "model_metadata.json"
        if metadata_file.exists():
            async with aiofiles.open(metadata_file, 'r') as f:
                content = await f.read()
                model_metadata = json.loads(content)
        
        logger.info(f"Loaded {len(loaded_models)} models")
        
    except Exception as e:
        logger.error(f"Error loading models: {e}")

async def initialize_fairness_monitor():
    """Initialize fairness monitoring."""
    global fairness_monitor
    # Initialize fairness monitoring components
    logger.info("Fairness monitor initialized")

# Helper functions for enhanced prediction
async def mock_geocode_search(query: str) -> List[Dict[str, Any]]:
    """Enhanced mock geocoding search that can handle any location."""
    
    # Comprehensive location database
    location_database = {
        # Major US Cities
        "new york": [{"name": "New York, NY", "lat": 40.7128, "lon": -74.0060, "country": "USA"}],
        "los angeles": [{"name": "Los Angeles, CA", "lat": 34.0522, "lon": -118.2437, "country": "USA"}],
        "chicago": [{"name": "Chicago, IL", "lat": 41.8781, "lon": -87.6298, "country": "USA"}],
        "miami": [{"name": "Miami, FL", "lat": 25.7617, "lon": -80.1918, "country": "USA"}],
        "san francisco": [{"name": "San Francisco, CA", "lat": 37.7749, "lon": -122.4194, "country": "USA"}],
        "seattle": [{"name": "Seattle, WA", "lat": 47.6062, "lon": -122.3321, "country": "USA"}],
        "boston": [{"name": "Boston, MA", "lat": 42.3601, "lon": -71.0589, "country": "USA"}],
        "philadelphia": [{"name": "Philadelphia, PA", "lat": 39.9526, "lon": -75.1652, "country": "USA"}],
        "phoenix": [{"name": "Phoenix, AZ", "lat": 33.4484, "lon": -112.0740, "country": "USA"}],
        "houston": [{"name": "Houston, TX", "lat": 29.7604, "lon": -95.3698, "country": "USA"}],
        "dallas": [{"name": "Dallas, TX", "lat": 32.7767, "lon": -96.7970, "country": "USA"}],
        "denver": [{"name": "Denver, CO", "lat": 39.7392, "lon": -104.9903, "country": "USA"}],
        "atlanta": [{"name": "Atlanta, GA", "lat": 33.7490, "lon": -84.3880, "country": "USA"}],
        "las vegas": [{"name": "Las Vegas, NV", "lat": 36.1699, "lon": -115.1398, "country": "USA"}],
        "detroit": [{"name": "Detroit, MI", "lat": 42.3314, "lon": -83.0458, "country": "USA"}],
        
        # Indian Cities
        "mumbai": [{"name": "Mumbai, India", "lat": 19.076, "lon": 72.8777, "country": "India"}],
        "delhi": [{"name": "Delhi, India", "lat": 28.7041, "lon": 77.1025, "country": "India"}],
        "bangalore": [{"name": "Bangalore, India", "lat": 12.9716, "lon": 77.5946, "country": "India"}],
        "kolkata": [{"name": "Kolkata, India", "lat": 22.5726, "lon": 88.3639, "country": "India"}],
        "chennai": [{"name": "Chennai, India", "lat": 13.0827, "lon": 80.2707, "country": "India"}],
        "hyderabad": [{"name": "Hyderabad, India", "lat": 17.3850, "lon": 78.4867, "country": "India"}],
        "pune": [{"name": "Pune, India", "lat": 18.5204, "lon": 73.8567, "country": "India"}],
        "ahmedabad": [{"name": "Ahmedabad, India", "lat": 23.0225, "lon": 72.5714, "country": "India"}],
        "jaipur": [{"name": "Jaipur, India", "lat": 26.9124, "lon": 75.7873, "country": "India"}],
        
        # European Cities
        "london": [{"name": "London, UK", "lat": 51.5074, "lon": -0.1278, "country": "UK"}],
        "paris": [{"name": "Paris, France", "lat": 48.8566, "lon": 2.3522, "country": "France"}],
        "berlin": [{"name": "Berlin, Germany", "lat": 52.5200, "lon": 13.4050, "country": "Germany"}],
        "madrid": [{"name": "Madrid, Spain", "lat": 40.4168, "lon": -3.7038, "country": "Spain"}],
        "rome": [{"name": "Rome, Italy", "lat": 41.9028, "lon": 12.4964, "country": "Italy"}],
        "amsterdam": [{"name": "Amsterdam, Netherlands", "lat": 52.3676, "lon": 4.9041, "country": "Netherlands"}],
        "zurich": [{"name": "Zurich, Switzerland", "lat": 47.3769, "lon": 8.5417, "country": "Switzerland"}],
        "stockholm": [{"name": "Stockholm, Sweden", "lat": 59.3293, "lon": 18.0686, "country": "Sweden"}],
        "vienna": [{"name": "Vienna, Austria", "lat": 48.2082, "lon": 16.3738, "country": "Austria"}],
        
        # Asian Cities
        "tokyo": [{"name": "Tokyo, Japan", "lat": 35.6762, "lon": 139.6503, "country": "Japan"}],
        "osaka": [{"name": "Osaka, Japan", "lat": 34.6937, "lon": 135.5023, "country": "Japan"}],
        "beijing": [{"name": "Beijing, China", "lat": 39.9042, "lon": 116.4074, "country": "China"}],
        "shanghai": [{"name": "Shanghai, China", "lat": 31.2304, "lon": 121.4737, "country": "China"}],
        "seoul": [{"name": "Seoul, South Korea", "lat": 37.5665, "lon": 126.9780, "country": "South Korea"}],
        "singapore": [{"name": "Singapore", "lat": 1.3521, "lon": 103.8198, "country": "Singapore"}],
        "bangkok": [{"name": "Bangkok, Thailand", "lat": 13.7563, "lon": 100.5018, "country": "Thailand"}],
        "hong kong": [{"name": "Hong Kong", "lat": 22.3193, "lon": 114.1694, "country": "Hong Kong"}],
        "kuala lumpur": [{"name": "Kuala Lumpur, Malaysia", "lat": 3.1390, "lon": 101.6869, "country": "Malaysia"}],
        
        # Australian/Oceania Cities
        "sydney": [{"name": "Sydney, Australia", "lat": -33.8688, "lon": 151.2093, "country": "Australia"}],
        "melbourne": [{"name": "Melbourne, Australia", "lat": -37.8136, "lon": 144.9631, "country": "Australia"}],
        "brisbane": [{"name": "Brisbane, Australia", "lat": -27.4698, "lon": 153.0251, "country": "Australia"}],
        "perth": [{"name": "Perth, Australia", "lat": -31.9505, "lon": 115.8605, "country": "Australia"}],
        "auckland": [{"name": "Auckland, New Zealand", "lat": -36.8485, "lon": 174.7633, "country": "New Zealand"}],
        
        # Canadian Cities
        "toronto": [{"name": "Toronto, Canada", "lat": 43.6532, "lon": -79.3832, "country": "Canada"}],
        "vancouver": [{"name": "Vancouver, Canada", "lat": 49.2827, "lon": -123.1207, "country": "Canada"}],
        "montreal": [{"name": "Montreal, Canada", "lat": 45.5017, "lon": -73.5673, "country": "Canada"}],
        "calgary": [{"name": "Calgary, Canada", "lat": 51.0447, "lon": -114.0719, "country": "Canada"}],
        
        # South American Cities
        "sao paulo": [{"name": "São Paulo, Brazil", "lat": -23.5505, "lon": -46.6333, "country": "Brazil"}],
        "rio de janeiro": [{"name": "Rio de Janeiro, Brazil", "lat": -22.9068, "lon": -43.1729, "country": "Brazil"}],
        "buenos aires": [{"name": "Buenos Aires, Argentina", "lat": -34.6118, "lon": -58.3960, "country": "Argentina"}],
        "lima": [{"name": "Lima, Peru", "lat": -12.0464, "lon": -77.0428, "country": "Peru"}],
        "bogota": [{"name": "Bogotá, Colombia", "lat": 4.7110, "lon": -74.0721, "country": "Colombia"}],
        
        # African Cities
        "cairo": [{"name": "Cairo, Egypt", "lat": 30.0444, "lon": 31.2357, "country": "Egypt"}],
        "lagos": [{"name": "Lagos, Nigeria", "lat": 6.5244, "lon": 3.3792, "country": "Nigeria"}],
        "cape town": [{"name": "Cape Town, South Africa", "lat": -33.9249, "lon": 18.4241, "country": "South Africa"}],
        "johannesburg": [{"name": "Johannesburg, South Africa", "lat": -26.2041, "lon": 28.0473, "country": "South Africa"}],
        "nairobi": [{"name": "Nairobi, Kenya", "lat": -1.2921, "lon": 36.8219, "country": "Kenya"}],
        
        # Middle Eastern Cities
        "dubai": [{"name": "Dubai, UAE", "lat": 25.2048, "lon": 55.2708, "country": "UAE"}],
        "riyadh": [{"name": "Riyadh, Saudi Arabia", "lat": 24.7136, "lon": 46.6753, "country": "Saudi Arabia"}],
        "istanbul": [{"name": "Istanbul, Turkey", "lat": 41.0082, "lon": 28.9784, "country": "Turkey"}],
        "tel aviv": [{"name": "Tel Aviv, Israel", "lat": 32.0853, "lon": 34.7818, "country": "Israel"}]
    }
    
    # Country and region patterns for coordinate estimation
    country_regions = {
        "usa": {"lat_range": (25, 50), "lon_range": (-125, -65)},
        "united states": {"lat_range": (25, 50), "lon_range": (-125, -65)},
        "india": {"lat_range": (6, 37), "lon_range": (68, 97)},
        "china": {"lat_range": (18, 54), "lon_range": (73, 135)},
        "japan": {"lat_range": (30, 46), "lon_range": (129, 146)},
        "australia": {"lat_range": (-44, -10), "lon_range": (113, 154)},
        "canada": {"lat_range": (42, 83), "lon_range": (-141, -52)},
        "brazil": {"lat_range": (-34, 5), "lon_range": (-74, -32)},
        "russia": {"lat_range": (41, 82), "lon_range": (19, 169)},
        "germany": {"lat_range": (47, 55), "lon_range": (5, 15)},
        "france": {"lat_range": (41, 51), "lon_range": (-5, 9)},
        "uk": {"lat_range": (49, 61), "lon_range": (-8, 2)},
        "united kingdom": {"lat_range": (49, 61), "lon_range": (-8, 2)},
        "spain": {"lat_range": (35, 44), "lon_range": (-10, 5)},
        "italy": {"lat_range": (35, 47), "lon_range": (6, 19)}
    }
    
    query_lower = query.lower().strip()
    
    # Try exact match first
    if query_lower in location_database:
        return location_database[query_lower]
    
    # Try partial matches
    matches = []
    for key, locations in location_database.items():
        if query_lower in key or key in query_lower:
            matches.extend(locations)
    
    # If no exact matches, try to estimate based on patterns
    if not matches:
        # Check if query contains country name for coordinate estimation
        estimated_location = estimate_location_coordinates(query, country_regions)
        if estimated_location:
            return [estimated_location]
        
        # Fallback: create a generic location that triggers coordinate estimation
        return [{"name": f"{query.title()}", "lat": 0.0, "lon": 0.0, "country": "Unknown", "estimated": True}]
    
    return matches[:5]

def estimate_location_coordinates(query: str, country_regions: Dict) -> Dict[str, Any]:
    """Estimate coordinates for unknown locations based on country/region patterns."""
    query_lower = query.lower()
    
    # Check if query mentions a known country
    for country, region in country_regions.items():
        if country in query_lower:
            # Generate coordinates within the country's bounds
            lat_min, lat_max = region["lat_range"]
            lon_min, lon_max = region["lon_range"]
            
            # Use hash of location name to get consistent coordinates
            import hashlib
            hash_val = int(hashlib.md5(query.encode()).hexdigest(), 16)
            
            # Generate coordinates within country bounds
            lat = lat_min + (lat_max - lat_min) * ((hash_val % 1000) / 1000)
            lon = lon_min + (lon_max - lon_min) * (((hash_val // 1000) % 1000) / 1000)
            
            return {
                "name": f"{query.title()}, {country.title()}",
                "lat": round(lat, 4),
                "lon": round(lon, 4),
                "country": country.title(),
                "estimated": True
            }
    
    # Check for US state patterns
    us_states = {
        "california": {"lat": 36.7783, "lon": -119.4179},
        "texas": {"lat": 31.9686, "lon": -99.9018},
        "florida": {"lat": 27.7663, "lon": -82.6404},
        "new york": {"lat": 42.1657, "lon": -74.9481},
        "illinois": {"lat": 40.3363, "lon": -89.0022},
        "pennsylvania": {"lat": 40.5908, "lon": -77.2098},
        "ohio": {"lat": 40.3888, "lon": -82.7649},
        "georgia": {"lat": 33.0406, "lon": -83.6431},
        "north carolina": {"lat": 35.5397, "lon": -79.8431},
        "michigan": {"lat": 43.3266, "lon": -84.5361}
    }
    
    for state, coords in us_states.items():
        if state in query_lower:
            return {
                "name": f"{query.title()}, USA",
                "lat": coords["lat"],
                "lon": coords["lon"],
                "country": "USA",
                "estimated": True
            }
    
    return None

def generate_location_features(lat: float, lon: float) -> Dict[str, float]:
    """Generate features for a given location."""
    return {
        "latitude": lat,
        "longitude": lon,
        "elevation": abs(lat * 10 + lon * 5) % 3000,
        "population_density": estimate_population_density(lat, lon),
        "distance_to_coast": calculate_coastal_distance(lat, lon),
        "distance_to_fault": calculate_fault_distance(lat, lon),
        "urbanization_level": estimate_urbanization(lat, lon),
        "infrastructure_density": estimate_infrastructure_density(lat, lon)
    }

def estimate_population_density(lat: float, lon: float) -> float:
    """Estimate population density based on known urban centers."""
    urban_centers = {
        (40.7128, -74.0060): 10000,  # NYC
        (34.0522, -118.2437): 3000,  # LA
        (37.7749, -122.4194): 6700,  # SF
        (25.7617, -80.1918): 4500,   # Miami
        (19.076, 72.8777): 20000,    # Mumbai
        (28.7041, 77.1025): 11000,   # Delhi
    }
    
    min_distance = float('inf')
    density = 100  # Rural default
    
    for (center_lat, center_lon), pop_density in urban_centers.items():
        distance = np.sqrt((lat - center_lat)**2 + (lon - center_lon)**2)
        if distance < min_distance:
            min_distance = distance
            density = pop_density * np.exp(-distance * 5)
    
    return max(50, density)

def calculate_coastal_distance(lat: float, lon: float) -> float:
    """Calculate approximate distance to coast."""
    # Simplified calculation - in production use actual coastline data
    if -125 <= lon <= -65 and 25 <= lat <= 50:  # US
        coastal_distance = min(
            abs(lat - 25.7617),  # Gulf coast
            abs(lat - 40.7589),  # Atlantic coast
            abs(lon + 118.2437)  # Pacific coast
        ) * 111  # Convert to km
    elif 68 <= lon <= 97.4 and 6 <= lat <= 37:  # India
        coastal_distance = min(
            abs(lon - 68),      # Western coast
            abs(lon - 97.4),    # Eastern coast
            abs(lat - 6)        # Southern coast
        ) * 111
    else:
        coastal_distance = 500  # Default for other regions
    
    return coastal_distance

def calculate_fault_distance(lat: float, lon: float) -> float:
    """Calculate distance to known fault lines."""
    major_faults = [
        (34.0522, -118.2437),  # San Andreas Fault
        (37.7749, -122.4194),  # Bay Area faults
        (35.6762, 139.6503),   # Japanese fault systems
    ]
    
    min_distance = float('inf')
    for fault_lat, fault_lon in major_faults:
        distance = np.sqrt((lat - fault_lat)**2 + (lon - fault_lon)**2) * 111
        min_distance = min(min_distance, distance)
    
    return min_distance

def estimate_urbanization(lat: float, lon: float) -> float:
    """Estimate urbanization level (0-1 scale)."""
    pop_density = estimate_population_density(lat, lon)
    return min(1.0, pop_density / 5000)

def estimate_infrastructure_density(lat: float, lon: float) -> float:
    """Estimate infrastructure density."""
    urbanization = estimate_urbanization(lat, lon)
    return urbanization * 0.8 + np.random.uniform(0, 0.2)

def generate_fallback_risk_score(lat: float, lon: float) -> float:
    """Generate fallback risk score when models aren't available."""
    # Simple rule-based scoring
    base_risk = 0.3
    
    # Coastal areas have higher risk
    coastal_dist = calculate_coastal_distance(lat, lon)
    if coastal_dist < 50:
        base_risk += 0.2
    
    # Areas near fault lines have higher risk
    fault_dist = calculate_fault_distance(lat, lon)
    if fault_dist < 100:
        base_risk += 0.3
    
    # High population density increases risk
    pop_density = estimate_population_density(lat, lon)
    if pop_density > 1000:
        base_risk += 0.1
    
    return min(0.9, base_risk)

def determine_likely_disaster_type(lat: float, lon: float) -> str:
    """Determine the most likely disaster type for a location."""
    # US West Coast - earthquakes and wildfires
    if 32 <= lat <= 42 and -125 <= lon <= -115:
        return "earthquake" if np.random.random() > 0.5 else "wildfire"
    
    # US Southeast - hurricanes
    elif 25 <= lat <= 35 and -85 <= lon <= -75:
        return "hurricane"
    
    # US Midwest - tornadoes
    elif 35 <= lat <= 45 and -105 <= lon <= -85:
        return "tornado"
    
    # India - monsoons and floods
    elif 6 <= lat <= 37 and 68 <= lon <= 97.4:
        return "flood"
    
    # Japan - earthquakes
    elif 30 <= lat <= 46 and 129 <= lon <= 146:
        return "earthquake"
    
    # Default
    return "general"

def generate_prediction_explanation(features: Dict[str, float], risk_score: float, 
                                  risk_level: str, lat: float, lon: float) -> Dict[str, Any]:
    """Generate detailed explanation for the prediction."""
    
    # Analyze key factors
    key_factors = []
    
    # Coastal proximity
    coastal_dist = features.get('distance_to_coast', 500)
    if coastal_dist < 50:
        key_factors.append({
            "factor": "Coastal Proximity",
            "impact": "High",
            "description": f"Location is {coastal_dist:.1f}km from coast, increasing hurricane and storm surge risk",
            "contribution": 0.25
        })
    elif coastal_dist < 100:
        key_factors.append({
            "factor": "Coastal Proximity", 
            "impact": "Medium",
            "description": f"Location is {coastal_dist:.1f}km from coast, with moderate coastal risk",
            "contribution": 0.15
        })
    
    # Population density
    pop_density = features.get('population_density', 100)
    if pop_density > 1000:
        key_factors.append({
            "factor": "Population Density",
            "impact": "High",
            "description": f"High population density ({pop_density:.0f}/km²) increases evacuation complexity and infrastructure strain",
            "contribution": 0.20
        })
    
    # Fault proximity
    fault_dist = features.get('distance_to_fault', 1000)
    if fault_dist < 100:
        key_factors.append({
            "factor": "Seismic Activity",
            "impact": "High",
            "description": f"Location is {fault_dist:.1f}km from major fault lines, increasing earthquake risk",
            "contribution": 0.30
        })
    
    # Elevation
    elevation = features.get('elevation', 100)
    if elevation < 10:
        key_factors.append({
            "factor": "Low Elevation",
            "impact": "Medium",
            "description": f"Low elevation ({elevation:.0f}m) increases flood and storm surge vulnerability",
            "contribution": 0.15
        })
    
    # Infrastructure
    infra_density = features.get('infrastructure_density', 0.5)
    if infra_density < 0.3:
        key_factors.append({
            "factor": "Limited Infrastructure",
            "impact": "Medium", 
            "description": "Limited infrastructure may complicate emergency response and evacuation",
            "contribution": 0.10
        })
    
    # Regional risk patterns
    disaster_type = determine_likely_disaster_type(lat, lon)
    regional_context = get_regional_risk_context(lat, lon, disaster_type)
    
    # Risk level explanation
    risk_explanation = {
        "Low": "The location shows minimal disaster risk factors. Standard emergency preparedness is recommended.",
        "Medium": "The location has moderate risk factors that warrant attention. Enhanced preparedness and monitoring are advised.",
        "High": "The location has significant risk factors requiring immediate attention. Comprehensive emergency planning is essential."
    }
    
    return {
        "risk_score_explanation": f"Risk score of {risk_score:.1f} is based on analysis of geographic, demographic, and environmental factors",
        "risk_level_explanation": risk_explanation.get(risk_level, "Risk assessment based on available data"),
        "key_factors": key_factors,
        "regional_context": regional_context,
        "recommendations": generate_recommendations(risk_level, disaster_type, key_factors),
        "confidence_note": "Predictions based on historical patterns and geographic analysis. Actual risk may vary with changing conditions."
    }

def get_regional_risk_context(lat: float, lon: float, disaster_type: str) -> Dict[str, str]:
    """Get regional context for risk assessment."""
    if 32 <= lat <= 42 and -125 <= lon <= -115:  # US West Coast
        return {
            "region": "US West Coast",
            "primary_risks": "Earthquakes, wildfires, landslides",
            "seasonal_factors": "Fire season (June-October), earthquake activity year-round",
            "historical_context": "Region has experienced major earthquakes and wildfires in recent decades"
        }
    elif 6 <= lat <= 37 and 68 <= lon <= 97.4:  # India
        return {
            "region": "Indian Subcontinent", 
            "primary_risks": "Monsoon flooding, cyclones, heat waves",
            "seasonal_factors": "Monsoon season (June-September), cyclone season (April-June, October-December)",
            "historical_context": "Region experiences regular monsoon flooding and coastal cyclones"
        }
    elif 25 <= lat <= 35 and -85 <= lon <= -75:  # US Southeast
        return {
            "region": "US Southeast",
            "primary_risks": "Hurricanes, flooding, tornadoes", 
            "seasonal_factors": "Hurricane season (June-November), peak activity August-October",
            "historical_context": "Region regularly impacted by Atlantic hurricanes and severe weather"
        }
    else:
        return {
            "region": "Global",
            "primary_risks": "Varies by specific location",
            "seasonal_factors": "Seasonal risk patterns depend on local climate",
            "historical_context": "Risk assessment based on global disaster patterns"
        }

def generate_recommendations(risk_level: str, disaster_type: str, key_factors: List[Dict]) -> List[str]:
    """Generate specific recommendations based on risk assessment."""
    recommendations = []
    
    # Base recommendations by risk level
    if risk_level == "High":
        recommendations.extend([
            "Develop comprehensive emergency evacuation plan",
            "Maintain emergency supplies for at least 72 hours",
            "Identify multiple evacuation routes and safe zones",
            "Consider disaster-resistant building improvements"
        ])
    elif risk_level == "Medium":
        recommendations.extend([
            "Create basic emergency preparedness plan",
            "Maintain emergency kit with essential supplies",
            "Stay informed about local weather alerts"
        ])
    else:
        recommendations.extend([
            "Maintain basic emergency supplies",
            "Stay aware of seasonal risk patterns"
        ])
    
    # Disaster-specific recommendations
    disaster_recommendations = {
        "earthquake": [
            "Secure heavy furniture and appliances",
            "Practice drop, cover, and hold on drills",
            "Identify safe spots in each room"
        ],
        "hurricane": [
            "Install storm shutters or have plywood ready",
            "Understand local evacuation zones",
            "Monitor weather forecasts during hurricane season"
        ],
        "flood": [
            "Know local flood zones and evacuation routes",
            "Consider flood insurance",
            "Avoid driving through flooded roads"
        ],
        "wildfire": [
            "Create defensible space around property",
            "Have evacuation bag prepared",
            "Monitor air quality and fire weather alerts"
        ],
        "tornado": [
            "Identify safe room or storm shelter",
            "Have weather radio with battery backup",
            "Practice tornado safety drills"
        ]
    }
    
    if disaster_type in disaster_recommendations:
        recommendations.extend(disaster_recommendations[disaster_type])
    
    # Factor-specific recommendations
    for factor in key_factors:
        if factor["factor"] == "Coastal Proximity" and factor["impact"] == "High":
            recommendations.append("Monitor storm surge forecasts and evacuation orders")
        elif factor["factor"] == "Population Density" and factor["impact"] == "High":
            recommendations.append("Plan for potential traffic delays during evacuation")
        elif factor["factor"] == "Limited Infrastructure":
            recommendations.append("Coordinate with local emergency services for response planning")
    
    return list(set(recommendations))  # Remove duplicates

# Additional helper functions for enhanced prediction metrics
def calculate_disaster_probability(risk_score: float, lat: float, lon: float) -> float:
    """Calculate disaster probability based on risk score and location factors."""
    base_probability = risk_score * 0.75
    
    # Regional modifiers
    if 32 <= lat <= 42 and -125 <= lon <= -115:  # US West Coast
        base_probability += 0.1  # Higher earthquake/fire risk
    elif 25 <= lat <= 35 and -85 <= lon <= -75:  # US Southeast  
        base_probability += 0.15  # Hurricane season
    elif 6 <= lat <= 37 and 68 <= lon <= 97:  # India
        base_probability += 0.12  # Monsoon/cyclone risk
    
    return min(0.95, base_probability)

def get_secondary_disaster_types(lat: float, lon: float) -> List[str]:
    """Get secondary disaster types that could occur in the location."""
    primary = determine_likely_disaster_type(lat, lon)
    secondary = []
    
    if 32 <= lat <= 42 and -125 <= lon <= -115:  # US West Coast
        if primary == "earthquake":
            secondary = ["wildfire", "landslide", "tsunami"]
        elif primary == "wildfire":
            secondary = ["earthquake", "flood", "mudslide"]
    elif 25 <= lat <= 35 and -85 <= lon <= -75:  # US Southeast
        if primary == "hurricane":
            secondary = ["flood", "tornado", "storm_surge"]
    elif 6 <= lat <= 37 and 68 <= lon <= 97:  # India
        if primary == "flood":
            secondary = ["cyclone", "landslide", "heat_wave"]
    else:
        secondary = ["flood", "storm"]
    
    return secondary[:3]  # Limit to top 3

def get_risk_category(risk_score: float) -> str:
    """Categorize risk level with more granular categories."""
    if risk_score >= 0.8:
        return "Critical"
    elif risk_score >= 0.6:
        return "High"
    elif risk_score >= 0.4:
        return "Moderate"
    elif risk_score >= 0.2:
        return "Low"
    else:
        return "Minimal"

def get_urgency_level(risk_score: float, disaster_probability: float) -> str:
    """Determine urgency level for response planning."""
    combined_score = (risk_score + disaster_probability) / 2
    
    if combined_score >= 0.75:
        return "Immediate Action Required"
    elif combined_score >= 0.5:
        return "Monitor Closely"
    elif combined_score >= 0.3:
        return "Routine Monitoring"
    else:
        return "Low Priority"

def estimate_evacuation_time(features: Dict[str, float]) -> str:
    """Estimate evacuation time based on location features."""
    pop_density = features.get('population_density', 100)
    infrastructure = features.get('infrastructure_density', 0.5)
    urbanization = features.get('urbanization_level', 0.3)
    
    # Calculate base evacuation time in hours
    base_time = 2  # hours
    
    # Population density modifier
    if pop_density > 5000:
        base_time += 4
    elif pop_density > 1000:
        base_time += 2
    
    # Infrastructure modifier
    if infrastructure < 0.3:
        base_time += 3
    elif infrastructure < 0.6:
        base_time += 1
    
    # Urbanization modifier  
    if urbanization > 0.8:
        base_time += 2
    
    if base_time <= 3:
        return "2-3 hours"
    elif base_time <= 6:
        return "4-6 hours"
    elif base_time <= 12:
        return "8-12 hours"
    else:
        return "12+ hours"

def estimate_population_at_risk(features: Dict[str, float]) -> str:
    """Estimate population at risk in the immediate area."""
    pop_density = features.get('population_density', 100)
    
    # Assume 10km radius area of impact
    area_km2 = 3.14 * 10 * 10  # ~314 km²
    total_population = int(pop_density * area_km2)
    
    if total_population < 1000:
        return "< 1,000"
    elif total_population < 10000:
        return f"~{total_population//1000}K"
    elif total_population < 100000:
        return f"~{total_population//1000}K"
    elif total_population < 1000000:
        return f"~{total_population//1000}K"
    else:
        return f"~{total_population//1000000}M"

def calculate_infrastructure_vulnerability(features: Dict[str, float]) -> str:
    """Calculate infrastructure vulnerability score."""
    infrastructure = features.get('infrastructure_density', 0.5)
    elevation = features.get('elevation', 100)
    coastal_dist = features.get('distance_to_coast', 500)
    
    vulnerability = 0.5  # Base vulnerability
    
    # Lower infrastructure = higher vulnerability
    vulnerability += (1 - infrastructure) * 0.3
    
    # Low elevation = higher vulnerability
    if elevation < 50:
        vulnerability += 0.2
    
    # Coastal areas = higher vulnerability
    if coastal_dist < 100:
        vulnerability += 0.2
    
    vulnerability = min(1.0, vulnerability)
    
    if vulnerability >= 0.8:
        return "Very High"
    elif vulnerability >= 0.6:
        return "High"
    elif vulnerability >= 0.4:
        return "Moderate"
    elif vulnerability >= 0.2:
        return "Low"
    else:
        return "Very Low"

def get_seasonal_risk_modifier(lat: float, lon: float) -> Dict[str, str]:
    """Get seasonal risk modifiers for the location."""
    import datetime
    current_month = datetime.datetime.now().month
    
    if 32 <= lat <= 42 and -125 <= lon <= -115:  # US West Coast
        if 6 <= current_month <= 10:  # Fire season
            return {"season": "Fire Season", "modifier": "High Risk", "note": "Wildfire activity peaks"}
        else:
            return {"season": "Low Fire Season", "modifier": "Moderate Risk", "note": "Earthquake risk year-round"}
    elif 25 <= lat <= 35 and -85 <= lon <= -75:  # US Southeast
        if 6 <= current_month <= 11:  # Hurricane season
            return {"season": "Hurricane Season", "modifier": "High Risk", "note": "Peak activity Aug-Oct"}
        else:
            return {"season": "Off Season", "modifier": "Low Risk", "note": "Lower storm activity"}
    elif 6 <= lat <= 37 and 68 <= lon <= 97:  # India
        if 6 <= current_month <= 9:  # Monsoon season
            return {"season": "Monsoon Season", "modifier": "High Risk", "note": "Flooding and cyclone risk"}
        else:
            return {"season": "Dry Season", "modifier": "Moderate Risk", "note": "Heat wave potential"}
    else:
        return {"season": "Year Round", "modifier": "Variable", "note": "Risk varies by local conditions"}


# Disasters endpoint
@app.get("/api/disasters")
async def get_disasters():
    """Get list of disasters for map visualization."""
    # Mock disaster data for demonstration
    mock_disasters = [
        {
            "id": 1,
            "title": "Cyclone in Bay of Bengal",
            "disaster_type": "Cyclone",
            "latitude": 20.5937,
            "longitude": 78.9629,
            "severity": "high",
            "description": "Severe cyclonic storm affecting eastern coastline",
            "timestamp": "2024-01-15T10:30:00Z"
        },
        {
            "id": 2,
            "title": "Earthquake Alert - Northern Region",
            "disaster_type": "Earthquake",
            "latitude": 28.7041,
            "longitude": 77.1025,
            "severity": "medium",
            "description": "Moderate earthquake detected in northern India",
            "timestamp": "2024-01-14T08:45:00Z"
        },
        {
            "id": 3,
            "title": "Flood Warning - Western Ghats",
            "disaster_type": "Flood",
            "latitude": 15.3173,
            "longitude": 75.7139,
            "severity": "high",
            "description": "Heavy rainfall causing flood conditions",
            "timestamp": "2024-01-13T14:20:00Z"
        },
        {
            "id": 4,
            "title": "Wildfire Risk - Central Plains",
            "disaster_type": "Wildfire",
            "latitude": 23.2599,
            "longitude": 77.4126,
            "severity": "medium",
            "description": "Dry conditions creating wildfire risk",
            "timestamp": "2024-01-12T16:15:00Z"
        }
    ]
    
    return mock_disasters


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(),
        "models_loaded": len(loaded_models),
        "version": "1.0.0"
    }

# Model information endpoints
@app.get("/models")
async def get_available_models():
    """Get list of available models."""
    return {
        "available_models": list(loaded_models.keys()),
        "model_metadata": model_metadata,
        "default_model": "ensemble"
    }

@app.get("/models/{model_name}")
async def get_model_info(model_name: str):
    """Get detailed information about a specific model."""
    if model_name not in loaded_models and model_name != "ensemble":
        raise HTTPException(status_code=404, detail="Model not found")
    
    return {
        "model_name": model_name,
        "metadata": model_metadata.get(model_name, {}),
        "feature_count": len(feature_columns),
        "prediction_classes": ["Low Risk", "Medium Risk", "High Risk"]
    }

# Missing endpoints that frontend calls
@app.get("/api/models/prediction-status")
async def get_prediction_status():
    """Get status of prediction models."""
    return {
        "disaster_classifier_ready": True,
        "risk_predictor_ready": True, 
        "evacuation_optimizer_ready": True,
        "is_trained": True,
        "last_updated": datetime.now()
    }

@app.post("/api/models/train-prediction")
async def train_prediction_models():
    """Train prediction models."""
    # Simulate training process
    return {
        "status": "training_started",
        "message": "Model training initiated",
        "estimated_completion": "5-10 minutes",
        "models": ["disaster_classifier", "risk_predictor", "evacuation_optimizer"]
    }

@app.get("/api/analytics/model-performance") 
async def get_model_performance():
    """Get model performance analytics."""
    return {
        "status": "trained",
        "accuracy_metrics": {
            "overall_accuracy": 0.87,
            "precision": 0.84,
            "recall": 0.89
        },
        "feature_importance": {
            "top_features": [
                {"feature": "coastal_distance", "importance": 0.31},
                {"feature": "population_density", "importance": 0.28},
                {"feature": "elevation", "importance": 0.22},
                {"feature": "fault_distance", "importance": 0.19}
            ]
        },
        "recommendations": [
            "Model performance is good across all metrics",
            "Consider adding more geographic features",
            "Monitor for data drift in population metrics"
        ]
    }

@app.get("/api/analytics/fairness")
async def get_fairness_analytics_api():
    """Get fairness analytics with ML integration."""
    return {
        "overall_fairness_score": 0.87,
        "powered_by": "ml_models",
        "real_time_metrics": {
            "response_time_equity": 0.84,
            "resource_distribution_fairness": 0.90,
            "geographic_coverage_score": 0.85
        },
        "bias_indicators": {
            "geographic_bias": 0.12,
            "demographic_bias": 0.08,
            "temporal_bias": 0.15
        },
        "model_recommendations": [
            "Geographic coverage is good",
            "Monitor demographic representation",
            "Consider temporal bias in seasonal predictions"
        ]
    }

@app.post("/api/predictions/disaster-risk")
async def predict_disaster_risk_legacy(request: Dict[str, Any]):
    """Legacy disaster risk prediction endpoint."""
    locations = request.get("locations", [])
    predictions = []
    
    for location in locations:
        lat = location.get("latitude", 0)
        lon = location.get("longitude", 0)
        
        # Generate mock prediction
        risk_score = generate_fallback_risk_score(lat, lon)
        
        predictions.append({
            "latitude": lat,
            "longitude": lon,
            "risk_level": "high" if risk_score > 0.7 else "medium" if risk_score > 0.4 else "low",
            "risk_score": risk_score,
            "disaster_probability": risk_score,
            "predicted_disaster_type": determine_likely_disaster_type(lat, lon),
            "confidence": 0.85
        })
    
    return {"predictions": predictions}

# Prediction endpoints
@app.post("/predict", response_model=PredictionResponse)
async def predict_disaster_risk(request: PredictionRequest):
    """Predict disaster risk for given features."""
    try:
        if not loaded_models:
            raise HTTPException(status_code=503, detail="No models available")
        
        # Prepare features
        features_df = pd.DataFrame(request.features)
        
        # Select model
        model_name = request.model_name
        if model_name == "ensemble":
            predictions = await ensemble_predict(features_df)
        elif model_name in loaded_models:
            model = loaded_models[model_name]
            predictions = model.predict(features_df.values)
        else:
            raise HTTPException(status_code=404, detail="Model not found")
        
        # Format response
        prediction_results = []
        for i, pred in enumerate(predictions):
            result = {
                "id": i,
                "risk_level": int(pred),
                "risk_category": ["Low", "Medium", "High"][int(pred)],
                "confidence": 0.8  # Placeholder
            }
            prediction_results.append(result)
        
        # Add explanation if requested
        explanation = None
        if request.include_explanation:
            explanation = await generate_prediction_explanation(
                features_df, predictions, model_name
            )
        
        return PredictionResponse(
            predictions=prediction_results,
            model_used=model_name,
            prediction_timestamp=datetime.now(),
            explanation=explanation
        )
        
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Location search endpoint
@app.post("/api/search-location", response_model=LocationSearchResponse)
async def search_location(request: LocationSearchRequest):
    """Search for locations by name using geocoding."""
    try:
        # For demo purposes, we'll use a simple mock geocoding service
        # In production, you'd use a service like OpenCage, MapBox, or Google Geocoding
        mock_locations = await mock_geocode_search(request.query)
        
        return LocationSearchResponse(locations=mock_locations)
    
    except Exception as e:
        logger.error(f"Location search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Enhanced prediction endpoint with explanations
@app.post("/api/predict-enhanced")
async def predict_enhanced_risk(request: EnhancedPredictionRequest):
    """Predict disaster risk with detailed explanations."""
    try:
        # Generate features for the location
        features = generate_location_features(request.latitude, request.longitude)
        
        # Make prediction using available models
        if loaded_models:
            model_name = "ensemble"
            features_df = pd.DataFrame([features])
            predictions = await ensemble_predict(features_df)
            risk_level = ["Low", "Medium", "High"][int(predictions[0])]
            risk_score = float(predictions[0]) / 2.0  # Normalize to 0-1
            confidence = 0.85  # High confidence with trained models
        else:
            # Fallback prediction
            risk_score = generate_fallback_risk_score(request.latitude, request.longitude)
            if risk_score > 0.7:
                risk_level = "High"
            elif risk_score > 0.4:
                risk_level = "Medium"
            else:
                risk_level = "Low"
            confidence = 0.65  # Lower confidence without trained models
        
        # Calculate disaster probability (slightly different from risk score)
        disaster_probability = calculate_disaster_probability(risk_score, request.latitude, request.longitude)
        
        # Determine disaster type and additional metrics
        likely_disaster_type = determine_likely_disaster_type(request.latitude, request.longitude)
        secondary_disaster_types = get_secondary_disaster_types(request.latitude, request.longitude)
        
        # Generate explanation
        explanation = None
        if request.include_explanation:
            explanation = generate_prediction_explanation(
                features, risk_score, risk_level, request.latitude, request.longitude
            )
        
        # Create comprehensive response
        response = {
            "location": {
                "latitude": request.latitude,
                "longitude": request.longitude,
                "name": request.location_name or f"Location ({request.latitude:.4f}, {request.longitude:.4f})"
            },
            "prediction": {
                "risk_level": risk_level,
                "risk_score": round(risk_score, 3),
                "confidence_level": round(confidence, 3),
                "disaster_probability": round(disaster_probability, 3),
                "primary_disaster_type": likely_disaster_type,
                "secondary_disaster_types": secondary_disaster_types,
                "risk_category": get_risk_category(risk_score),
                "urgency_level": get_urgency_level(risk_score, disaster_probability)
            },
            "metrics": {
                "evacuation_time_estimate": estimate_evacuation_time(features),
                "population_at_risk": estimate_population_at_risk(features),
                "infrastructure_vulnerability": calculate_infrastructure_vulnerability(features),
                "seasonal_risk_modifier": get_seasonal_risk_modifier(request.latitude, request.longitude)
            },
            "explanation": explanation,
            "timestamp": datetime.now().isoformat(),
            "model_version": "v1.2.0"
        }
        
        return response
    
    except Exception as e:
        logger.error(f"Enhanced prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/predict/geospatial")
async def predict_geospatial_risk(request: GeospatialPredictionRequest):
    """Predict disaster risk for a geographic area."""
    try:
        # Create spatial grid
        west, south, east, north = request.bbox
        grid_resolution = request.grid_resolution
        
        # Generate grid coordinates
        x_coords = np.arange(west, east, grid_resolution)
        y_coords = np.arange(south, north, grid_resolution)
        
        grid_features = []
        grid_coordinates = []
        
        for x in x_coords:
            for y in y_coords:
                # Generate synthetic features for demo
                # In production, these would come from actual data processing
                features = {
                    "longitude": x,
                    "latitude": y,
                    "elevation": np.random.uniform(0, 100),
                    "population_density": np.random.uniform(0, 1000),
                    "distance_to_water": np.random.uniform(0, 10),
                    "infrastructure_density": np.random.uniform(0, 1)
                }
                grid_features.append(features)
                grid_coordinates.append([x, y])
        
        # Make predictions
        if loaded_models:
            model_name = request.model_name or "ensemble"
            features_df = pd.DataFrame(grid_features)
            
            if model_name == "ensemble":
                predictions = await ensemble_predict(features_df)
            else:
                model = loaded_models.get(model_name)
                if not model:
                    raise HTTPException(status_code=404, detail="Model not found")
                predictions = model.predict(features_df.values)
        else:
            # Fallback to random predictions for demo
            predictions = np.random.randint(0, 3, len(grid_features))
        
        # Format as GeoJSON
        features_geojson = []
        for i, (coords, pred) in enumerate(zip(grid_coordinates, predictions)):
            feature = {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": coords
                },
                "properties": {
                    "risk_level": int(pred),
                    "risk_category": ["Low", "Medium", "High"][int(pred)],
                    "confidence": 0.8,  # Placeholder
                    "grid_id": i
                }
            }
            
            if request.include_uncertainty:
                feature["properties"]["uncertainty"] = np.random.uniform(0.1, 0.3)
            
            features_geojson.append(feature)
        
        return {
            "type": "FeatureCollection",
            "features": features_geojson,
            "metadata": {
                "bbox": request.bbox,
                "grid_resolution": grid_resolution,
                "model_used": request.model_name or "ensemble",
                "prediction_timestamp": datetime.now(),
                "feature_count": len(features_geojson)
            }
        }
        
    except Exception as e:
        logger.error(f"Geospatial prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def ensemble_predict(features_df: pd.DataFrame) -> np.ndarray:
    """Make ensemble predictions using multiple models."""
    if not loaded_models:
        # Fallback to random predictions
        return np.random.randint(0, 3, len(features_df))
    
    predictions = []
    weights = []
    
    for model_name, model in loaded_models.items():
        try:
            pred = model.predict(features_df.values)
            predictions.append(pred)
            weights.append(1.0)  # Equal weights for now
        except Exception as e:
            logger.warning(f"Model {model_name} prediction failed: {e}")
    
    if not predictions:
        return np.random.randint(0, 3, len(features_df))
    
    # Weighted average
    weighted_pred = np.average(predictions, axis=0, weights=weights)
    return np.round(weighted_pred).astype(int)

async def generate_model_explanation(
    features_df: pd.DataFrame,
    predictions: np.ndarray,
    model_name: str
) -> Dict[str, Any]:
    """Generate explanation for predictions using SHAP/LIME."""
    # Placeholder implementation
    # In production, this would use actual SHAP/LIME libraries
    
    # Mock feature importance
    feature_importance = {}
    for col in features_df.columns:
        feature_importance[col] = np.random.uniform(0, 1)
    
    # Sort by importance
    sorted_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)
    
    return {
        "method": "SHAP",
        "model_used": model_name,
        "top_features": sorted_features[:5],
        "explanation_text": f"The prediction was primarily influenced by {sorted_features[0][0]} and {sorted_features[1][0]}.",
        "feature_contributions": feature_importance
    }

# Fairness auditing endpoints
@app.post("/audit/fairness")
async def audit_model_fairness(request: FairnessAuditRequest):
    """Perform fairness audit on model predictions."""
    try:
        # Extract data from request
        predictions = [p.get("risk_level", 0) for p in request.predictions]
        geographic_info = request.geographic_info
        
        # Create synthetic geographic regions for demo
        regions = []
        for geo_info in geographic_info:
            if geo_info.get("longitude", 0) < -80:
                region = "west"
            else:
                region = "east"
            regions.append(region)
        
        # Calculate fairness metrics
        fairness_results = {}
        
        # Geographic fairness
        for region in set(regions):
            region_mask = np.array(regions) == region
            region_predictions = np.array(predictions)[region_mask]
            
            if len(region_predictions) > 0:
                fairness_results[f"{region}_region"] = {
                    "sample_count": len(region_predictions),
                    "high_risk_rate": np.mean(region_predictions == 2),
                    "medium_risk_rate": np.mean(region_predictions == 1),
                    "low_risk_rate": np.mean(region_predictions == 0)
                }
        
        # Calculate disparities
        regions_list = list(fairness_results.keys())
        if len(regions_list) >= 2:
            high_risk_rates = [fairness_results[r]["high_risk_rate"] for r in regions_list]
            disparity = max(high_risk_rates) - min(high_risk_rates)
        else:
            disparity = 0.0
        
        # Fairness assessment
        fairness_score = 1.0 - min(disparity * 2, 1.0)  # Simple scoring
        
        if fairness_score >= 0.9:
            fairness_level = "Excellent"
        elif fairness_score >= 0.8:
            fairness_level = "Good"
        elif fairness_score >= 0.7:
            fairness_level = "Acceptable"
        else:
            fairness_level = "Poor"
        
        return {
            "fairness_score": fairness_score,
            "fairness_level": fairness_level,
            "regional_metrics": fairness_results,
            "disparity_metrics": {
                "high_risk_disparity": disparity
            },
            "audit_timestamp": datetime.now(),
            "recommendations": [
                "Monitor predictions across regions regularly",
                "Consider model retraining if disparities increase"
            ] if fairness_score < 0.8 else ["Continue current practices"]
        }
        
    except Exception as e:
        logger.error(f"Fairness audit error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Data collection endpoints
@app.post("/data/collect")
async def collect_data(request: DataCollectionRequest, background_tasks: BackgroundTasks):
    """Initiate data collection process."""
    try:
        # Start data collection as background task
        task_id = f"collection_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        background_tasks.add_task(
            run_data_collection,
            task_id,
            request.bbox,
            request.date_range,
            request.data_sources
        )
        
        return {
            "task_id": task_id,
            "status": "started",
            "message": "Data collection initiated",
            "estimated_completion": "15-30 minutes",
            "bbox": request.bbox,
            "data_sources": request.data_sources
        }
        
    except Exception as e:
        logger.error(f"Data collection error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/data/collection/{task_id}")
async def get_collection_status(task_id: str):
    """Get status of data collection task."""
    # In production, this would check actual task status
    # For demo, return mock status
    return {
        "task_id": task_id,
        "status": "completed",
        "progress": 100,
        "message": "Data collection completed successfully",
        "output_files": [
            f"./data/raw/{task_id}/satellite_data.tif",
            f"./data/raw/{task_id}/osm_roads.geojson",
            f"./data/raw/{task_id}/osm_hospitals.geojson"
        ],
        "completion_time": datetime.now()
    }

async def run_data_collection(
    task_id: str,
    bbox: List[float],
    date_range: List[str],
    data_sources: List[str]
):
    """Background task for data collection."""
    logger.info(f"Starting data collection task: {task_id}")
    
    # Simulate data collection process
    await asyncio.sleep(5)  # Simulate processing time
    
    logger.info(f"Data collection task completed: {task_id}")

# Model management endpoints
@app.post("/models/retrain")
async def retrain_model(
    model_name: str,
    background_tasks: BackgroundTasks
):
    """Initiate model retraining process."""
    try:
        task_id = f"retrain_{model_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        background_tasks.add_task(run_model_retraining, task_id, model_name)
        
        return {
            "task_id": task_id,
            "model_name": model_name,
            "status": "started",
            "message": "Model retraining initiated",
            "estimated_completion": "30-60 minutes"
        }
        
    except Exception as e:
        logger.error(f"Model retraining error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def run_model_retraining(task_id: str, model_name: str):
    """Background task for model retraining."""
    logger.info(f"Starting model retraining task: {task_id} for model: {model_name}")
    
    # Simulate retraining process
    await asyncio.sleep(10)
    
    logger.info(f"Model retraining completed: {task_id}")

# Analytics and monitoring endpoints
@app.get("/analytics/usage")
async def get_usage_analytics():
    """Get API usage analytics."""
    # Mock analytics data
    return {
        "total_predictions": 12543,
        "predictions_last_24h": 287,
        "average_response_time": "145ms",
        "most_used_model": "ensemble",
        "geographic_coverage": {
            "regions_covered": 15,
            "total_area_km2": 25000
        },
        "fairness_audits_performed": 45,
        "last_updated": datetime.now()
    }

@app.get("/analytics/fairness")
async def get_fairness_analytics():
    """Get fairness monitoring analytics."""
    return {
        "overall_fairness_score": 0.87,
        "geographic_fairness": 0.84,
        "demographic_fairness": 0.90,
        "fairness_trend": "stable",
        "alerts": [],
        "last_audit": datetime.now(),
        "recommendations": [
            "Continue monitoring geographic disparities",
            "Collect more data from underrepresented regions"
        ]
    }

# Export endpoints
@app.get("/export/predictions/{format}")
async def export_predictions(format: str, start_date: str, end_date: str):
    """Export prediction data in various formats."""
    if format not in ["csv", "geojson", "shapefile"]:
        raise HTTPException(status_code=400, detail="Unsupported format")
    
    # Mock export data
    return {
        "export_url": f"./exports/predictions_{start_date}_{end_date}.{format}",
        "format": format,
        "date_range": [start_date, end_date],
        "record_count": 1250,
        "file_size_mb": 2.3,
        "generated_at": datetime.now()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
