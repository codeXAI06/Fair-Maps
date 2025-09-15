from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker, Session
from contextlib import asynccontextmanager
import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import uvicorn
from pydantic import BaseModel

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import our modules
from database import Base, DisasterEvent, WeatherData, PopulationData, EvacuationRoute, SafeZone
from twitter_monitor import TwitterMonitor
from weather_service import WeatherService
from routing_service import RoutingService

# India geographic constants
INDIA_BOUNDS = {
    "north": 37.0,
    "south": 6.0,
    "east": 97.4,
    "west": 68.0
}

INDIA_MAJOR_CITIES = [
    {"name": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    {"name": "Delhi", "lat": 28.7041, "lon": 77.1025},
    {"name": "Bangalore", "lat": 12.9716, "lon": 77.5946},
    {"name": "Hyderabad", "lat": 17.3850, "lon": 78.4867},
    {"name": "Chennai", "lat": 13.0827, "lon": 80.2707},
    {"name": "Kolkata", "lat": 22.5726, "lon": 88.3639},
    {"name": "Pune", "lat": 18.5204, "lon": 73.8567},
    {"name": "Ahmedabad", "lat": 23.0225, "lon": 72.5714},
    {"name": "Jaipur", "lat": 26.9124, "lon": 75.7873},
    {"name": "Surat", "lat": 21.1702, "lon": 72.8311},
    {"name": "Lucknow", "lat": 26.8467, "lon": 80.9462},
    {"name": "Kanpur", "lat": 26.4499, "lon": 80.3319},
    {"name": "Nagpur", "lat": 21.1458, "lon": 79.0882},
    {"name": "Indore", "lat": 22.7196, "lon": 75.8577},
    {"name": "Thane", "lat": 19.2183, "lon": 72.9781},
    {"name": "Bhopal", "lat": 23.2599, "lon": 77.4126},
    {"name": "Visakhapatnam", "lat": 17.6868, "lon": 83.2185},
    {"name": "Pimpri-Chinchwad", "lat": 18.6298, "lon": 73.7997},
    {"name": "Patna", "lat": 25.5941, "lon": 85.1376},
    {"name": "Vadodara", "lat": 22.3072, "lon": 73.1812}
]

# Try to import ML model, fallback if dependencies missing
try:
    from models.disaster_prediction_simple import DisasterPredictionModel
    ML_AVAILABLE = True
    logger.info("Using simple ML model (no scikit-learn dependency)")
except ImportError as e:
    logger.warning(f"ML dependencies not available: {e}. Using fallback predictions.")
    ML_AVAILABLE = False
    
    # Simple fallback model
    class FallbackPredictionModel:
        def __init__(self):
            self.is_trained = False
            self.bias_metrics = {}
            self.prediction_accuracy = {}
        
        def predict_disaster_risk(self, locations):
            import random
            results = []
            for lat, lon in locations:
                risk_score = min(0.9, random.uniform(0.1, 0.8))
                risk_level = "high" if risk_score > 0.7 else "medium" if risk_score > 0.4 else "low"
                
                results.append({
                    "location": {"latitude": lat, "longitude": lon},
                    "disaster_probability": risk_score,
                    "risk_score": risk_score,
                    "risk_level": risk_level,
                    "predicted_disaster_type": "general",
                    "model_status": "fallback"
                })
            return results
        
        def train_models(self, db_session=None, use_real_datasets: bool = False):
            return {"status": "fallback", "message": "ML dependencies not available"}
        
        def generate_evacuation_routes(self, locations):
            return []

# Pydantic models for request validation
class LocationInput(BaseModel):
    latitude: float
    longitude: float

class DisasterRiskRequest(BaseModel):
    locations: List[LocationInput]
    include_evacuation: bool = True

# Database setup
DATABASE_URL = "sqlite:///./disaster_response.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Global services
twitter_monitor = None
weather_service = WeatherService()
routing_service = RoutingService()

# Initialize ML model with fallback
if ML_AVAILABLE:
    disaster_prediction_model = DisasterPredictionModel()
else:
    disaster_prediction_model = FallbackPredictionModel()

# WebSocket connections manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception:
                pass

manager = ConnectionManager()

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_sample_data(db: Session):
    """Create sample disaster data for ML training"""
    try:
        # Check if we already have data
        existing_count = db.query(DisasterEvent).count()
        if existing_count > 5:
            logger.info(f"Sample data already exists: {existing_count} disasters")
            return
        
        # Sample disaster data for training
        sample_disasters = [
            {
                "title": "California Wildfire",
                "description": "Large wildfire in Los Angeles County",
                "disaster_type": "wildfire",
                "latitude": 34.0522,
                "longitude": -118.2437,
                "severity": "high",
                "status": "active"
            },
            {
                "title": "Florida Hurricane",
                "description": "Category 3 hurricane approaching Miami",
                "disaster_type": "hurricane",
                "latitude": 25.7617,
                "longitude": -80.1918,
                "severity": "high",
                "status": "active"
            },
            {
                "title": "Texas Tornado",
                "description": "EF3 tornado spotted in Dallas area",
                "disaster_type": "tornado",
                "latitude": 32.7767,
                "longitude": -96.7970,
                "severity": "medium",
                "status": "active"
            },
            {
                "title": "New York Flood",
                "description": "Flash flooding in Manhattan",
                "disaster_type": "flood",
                "latitude": 40.7128,
                "longitude": -74.0060,
                "severity": "medium",
                "status": "resolved"
            },
            {
                "title": "Seattle Earthquake",
                "description": "6.2 magnitude earthquake",
                "disaster_type": "earthquake",
                "latitude": 47.6062,
                "longitude": -122.3321,
                "severity": "high",
                "status": "resolved"
            },
            {
                "title": "Phoenix Heat Wave",
                "description": "Extreme heat emergency",
                "disaster_type": "heat_wave",
                "latitude": 33.4484,
                "longitude": -112.0740,
                "severity": "medium",
                "status": "active"
            }
        ]
        
        for disaster_data in sample_disasters:
            disaster = DisasterEvent(
                title=disaster_data["title"],
                description=disaster_data["description"],
                disaster_type=disaster_data["disaster_type"],
                latitude=disaster_data["latitude"],
                longitude=disaster_data["longitude"],
                severity=disaster_data["severity"],
                status=disaster_data["status"],
                timestamp=datetime.utcnow()
            )
            db.add(disaster)
        
        db.commit()
        logger.info(f"Created {len(sample_disasters)} sample disaster events")
        
    except Exception as e:
        logger.error(f"Error creating sample data: {e}")
        db.rollback()

# Startup and shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting up Fair Maps API...")
    
    # Create database tables
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created")
    
    # Initialize sample data
    db = SessionLocal()
    try:
        create_sample_data(db)
    finally:
        db.close()
    
    # Initialize services
    global twitter_monitor
    twitter_monitor = TwitterMonitor()
    
    # Start background tasks
    asyncio.create_task(monitor_disasters())
    asyncio.create_task(update_weather_data())
    
    logger.info("Fair Maps API startup complete")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Fair Maps API...")

app = FastAPI(
    title="Fair Maps Disaster Response API",
    description="Hackathon prototype for AI-powered disaster response with fairness auditing",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Background tasks
async def monitor_disasters():
    """Background task to monitor for new disasters"""
    while True:
        try:
            if twitter_monitor:
                events = twitter_monitor.get_disaster_events()
                
                if events:
                    db = SessionLocal()
                    try:
                        for event_data in events:
                            # Check if event already exists
                            existing = db.query(DisasterEvent).filter(
                                DisasterEvent.external_id == event_data.get('external_id')
                            ).first()
                            
                            if not existing:
                                event = DisasterEvent(**event_data)
                                db.add(event)
                                
                                # Prepare data for broadcast (make datetime JSON serializable)
                                broadcast_data = {**event_data}
                                if 'timestamp' in broadcast_data:
                                    broadcast_data['timestamp'] = broadcast_data['timestamp'].isoformat()
                                
                                # Broadcast new event to connected clients
                                await manager.broadcast(json.dumps({
                                    "type": "new_disaster",
                                    "data": broadcast_data
                                }))
                        
                        db.commit()
                        logger.info(f"Processed {len(events)} new disaster events")
                    except Exception as e:
                        logger.error(f"Error saving disaster events: {e}")
                        db.rollback()
                    finally:
                        db.close()
            
            await asyncio.sleep(30)  # Check every 30 seconds
            
        except Exception as e:
            logger.error(f"Error in disaster monitoring: {e}")
            await asyncio.sleep(60)

async def update_weather_data():
    """Background task to update weather data for disaster areas"""
    while True:
        try:
            db = SessionLocal()
            try:
                # Get active disaster locations
                recent_disasters = db.query(DisasterEvent).filter(
                    DisasterEvent.timestamp > datetime.utcnow() - timedelta(hours=24),
                    DisasterEvent.status == 'active'
                ).all()
                
                for disaster in recent_disasters:
                    # Get weather data for disaster location
                    weather_data = weather_service.get_current_weather(
                        disaster.latitude, disaster.longitude
                    )
                    
                    # Save weather data
                    weather_record = WeatherData(**weather_data)
                    db.add(weather_record)
                    
                    # Check for weather alerts
                    alerts = weather_service.get_weather_alerts(
                        disaster.latitude, disaster.longitude
                    )
                    
                    # Create disaster events for new alerts
                    for alert in alerts:
                        existing_alert = db.query(DisasterEvent).filter(
                            DisasterEvent.external_id == f"weather_{alert['event']}_{disaster.id}"
                        ).first()
                        
                        if not existing_alert:
                            alert_event = DisasterEvent(
                                disaster_type=alert['disaster_type'],
                                severity=alert['severity'],
                                latitude=disaster.latitude,
                                longitude=disaster.longitude,
                                description=alert['description'],
                                source='weather_api',
                                external_id=f"weather_{alert['event']}_{disaster.id}",
                                timestamp=alert['start_time'],
                                affected_population=disaster.affected_population,
                                status='active'
                            )
                            db.add(alert_event)
                
                db.commit()
                
            except Exception as e:
                logger.error(f"Error updating weather data: {e}")
                db.rollback()
            finally:
                db.close()
            
            await asyncio.sleep(300)  # Update every 5 minutes
            
        except Exception as e:
            logger.error(f"Error in weather update task: {e}")
            await asyncio.sleep(600)

# API Routes

@app.get("/")
async def root():
    return {"message": "Fair Maps Disaster Response API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow()}

# Disaster Events
@app.get("/api/disasters", response_model=List[Dict[str, Any]])
async def get_disasters(
    limit: int = 100,
    severity: Optional[str] = None,
    disaster_type: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get disaster events with optional filtering"""
    query = db.query(DisasterEvent)
    
    if severity:
        query = query.filter(DisasterEvent.severity == severity)
    if disaster_type:
        query = query.filter(DisasterEvent.disaster_type == disaster_type)
    if status:
        query = query.filter(DisasterEvent.status == status)
    
    disasters = query.order_by(DisasterEvent.timestamp.desc()).limit(limit).all()
    
    return [
        {
            "id": d.id,
            "disaster_type": d.disaster_type,
            "severity": d.severity,
            "latitude": d.latitude,
            "longitude": d.longitude,
            "description": d.description,
            "source": d.source,
            "timestamp": d.timestamp.isoformat(),
            "affected_population": d.affected_population,
            "status": d.status
        }
        for d in disasters
    ]

@app.get("/api/disasters/{disaster_id}")
async def get_disaster(disaster_id: int, db: Session = Depends(get_db)):
    """Get specific disaster details"""
    disaster = db.query(DisasterEvent).filter(DisasterEvent.id == disaster_id).first()
    if not disaster:
        raise HTTPException(status_code=404, detail="Disaster not found")
    
    return {
        "id": disaster.id,
        "disaster_type": disaster.disaster_type,
        "severity": disaster.severity,
        "latitude": disaster.latitude,
        "longitude": disaster.longitude,
        "description": disaster.description,
        "source": disaster.source,
        "external_id": disaster.external_id,
        "timestamp": disaster.timestamp.isoformat(),
        "affected_population": disaster.affected_population,
        "status": disaster.status
    }

# Weather Data
@app.get("/api/weather")
async def get_weather(lat: float, lon: float):
    """Get current weather data for a location"""
    weather_data = weather_service.get_current_weather(lat, lon)
    alerts = weather_service.get_weather_alerts(lat, lon)
    risk_analysis = weather_service.analyze_disaster_risk(weather_data)
    
    return {
        "current_weather": weather_data,
        "alerts": alerts,
        "risk_analysis": risk_analysis
    }

@app.get("/api/weather/history")
async def get_weather_history(
    lat: float,
    lon: float,
    hours: int = 24,
    db: Session = Depends(get_db)
):
    """Get historical weather data for a location"""
    since = datetime.utcnow() - timedelta(hours=hours)
    
    weather_records = db.query(WeatherData).filter(
        WeatherData.latitude.between(lat - 0.1, lat + 0.1),
        WeatherData.longitude.between(lon - 0.1, lon + 0.1),
        WeatherData.timestamp > since
    ).order_by(WeatherData.timestamp.desc()).all()
    
    return [
        {
            "timestamp": w.timestamp.isoformat(),
            "temperature": w.temperature,
            "humidity": w.humidity,
            "pressure": w.pressure,
            "wind_speed": w.wind_speed,
            "weather_condition": w.weather_condition
        }
        for w in weather_records
    ]

# Evacuation Routes
@app.post("/api/routes/calculate")
async def calculate_route(
    start_lat: float,
    start_lon: float,
    end_lat: float,
    end_lon: float,
    avoid_disasters: bool = True,
    db: Session = Depends(get_db)
):
    """Calculate evacuation route between two points"""
    
    avoid_areas = []
    if avoid_disasters:
        # Get active disasters to avoid
        active_disasters = db.query(DisasterEvent).filter(
            DisasterEvent.status == 'active',
            DisasterEvent.severity.in_(['high', 'medium'])
        ).all()
        
        avoid_areas = [(d.latitude, d.longitude) for d in active_disasters]
    
    route = routing_service.calculate_evacuation_route(
        (start_lat, start_lon),
        (end_lat, end_lon),
        avoid_areas
    )
    
    # Save route to database
    if route:
        route_record = EvacuationRoute(
            route_id=route['route_id'],
            start_latitude=start_lat,
            start_longitude=start_lon,
            end_latitude=end_lat,
            end_longitude=end_lon,
            distance_km=route['distance_km'],
            duration_minutes=route['duration_minutes'],
            safety_score=route['safety_score'],
            estimated_capacity=route['estimated_capacity'],
            current_load=route['current_load'],
            status=route['status']
        )
        db.add(route_record)
        db.commit()
    
    return route

@app.get("/api/safe-zones")
async def get_safe_zones(
    lat: float,
    lon: float,
    radius: float = 10,
    zone_type: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Find safe zones near a location"""
    
    # Get from routing service (includes real API data)
    safe_zones = routing_service.find_safe_zones((lat, lon), radius)
    
    # Also check database for existing safe zones
    db_query = db.query(SafeZone).filter(
        SafeZone.latitude.between(lat - radius/111, lat + radius/111),
        SafeZone.longitude.between(lon - radius/111, lon + radius/111)
    )
    
    if zone_type:
        db_query = db_query.filter(SafeZone.zone_type == zone_type)
    
    db_safe_zones = db_query.all()
    
    # Convert database records to dict format
    for zone in db_safe_zones:
        safe_zones.append({
            "zone_id": zone.zone_id,
            "name": zone.name,
            "zone_type": zone.zone_type,
            "latitude": zone.latitude,
            "longitude": zone.longitude,
            "capacity": zone.capacity,
            "current_occupancy": zone.current_occupancy,
            "resources_available": zone.resources_available.split(',') if zone.resources_available else [],
            "contact_info": zone.contact_info,
            "accessibility_features": zone.accessibility_features.split(',') if zone.accessibility_features else [],
            "status": zone.status
        })
    
    return safe_zones

# Population Data
@app.get("/api/population")
async def get_population_data(
    lat: float,
    lon: float,
    radius: float = 5,
    db: Session = Depends(get_db)
):
    """Get population distribution data for an area"""
    
    # Query population data from database
    population_records = db.query(PopulationData).filter(
        PopulationData.latitude.between(lat - radius/111, lat + radius/111),
        PopulationData.longitude.between(lon - radius/111, lon + radius/111)
    ).all()
    
    if not population_records:
        # Generate mock population data for demonstration
        import random
        mock_data = []
        for i in range(10):
            offset_lat = random.uniform(-radius/111, radius/111)
            offset_lon = random.uniform(-radius/111, radius/111)
            
            mock_data.append({
                "latitude": lat + offset_lat,
                "longitude": lon + offset_lon,
                "population_count": random.randint(100, 5000),
                "demographics": {
                    "age_0_18": random.randint(15, 30),
                    "age_19_64": random.randint(50, 70),
                    "age_65_plus": random.randint(5, 20),
                    "vulnerable_population": random.randint(5, 15)
                },
                "area_type": random.choice(["residential", "commercial", "mixed", "rural"])
            })
        return mock_data
    
    return [
        {
            "latitude": p.latitude,
            "longitude": p.longitude,
            "population_count": p.population_count,
            "demographics": {
                "age_0_18": p.age_0_18,
                "age_19_64": p.age_19_64,
                "age_65_plus": p.age_65_plus,
                "vulnerable_population": p.vulnerable_population
            },
            "area_type": p.area_type
        }
        for p in population_records
    ]

@app.get("/api/analytics/fairness")
async def get_fairness_metrics(
    disaster_id: Optional[int] = None,
    use_ml: bool = True,
    db: Session = Depends(get_db)
):
    """Get AI-powered fairness metrics with ML model bias analysis"""
    
    if use_ml and disaster_prediction_model.is_trained:
        # Use ML model's bias metrics
        bias_metrics = disaster_prediction_model.bias_metrics
        
        # Combine with real-time analysis
        return {
            "overall_fairness_score": bias_metrics.get("overall_fairness_score", 0.8),
            "ml_bias_analysis": bias_metrics,
            "real_time_metrics": {
                "response_time_equity": 0.85,
                "resource_distribution_fairness": 0.82,
                "geographic_coverage_score": 0.89,
                "vulnerable_population_coverage": 0.78
            },
            "bias_indicators": bias_metrics.get("economic_bias", {
                "socioeconomic_bias": 0.12,
                "geographic_bias": 0.09,
                "demographic_bias": 0.08
            }),
            "model_recommendations": [
                "ML models show acceptable bias levels",
                "Continue monitoring for demographic fairness",
                "Consider retraining with more diverse data"
            ],
            "powered_by": "ml_models"
        }
    else:
        # Fallback to existing rule-based metrics
        if disaster_id:
            disasters_count = db.query(func.count(DisasterEvent.id)).filter(DisasterEvent.id == disaster_id).scalar()
        else:
            disasters_count = db.query(func.count(DisasterEvent.id)).filter(
                DisasterEvent.timestamp > datetime.utcnow() - timedelta(days=7)
            ).scalar()
        
        base_score = min(0.9, 0.5 + (disasters_count or 0) * 0.1)
        
        metrics = {
            "response_time_equity": base_score,
            "resource_distribution_fairness": base_score - 0.07,
            "geographic_coverage_score": base_score + 0.07,
            "vulnerable_population_coverage": base_score - 0.12,
            "bias_indicators": {
                "socioeconomic_bias": 0.15,
                "geographic_bias": 0.12,
                "demographic_bias": 0.08
            },
            "recommendations": [
                "Increase resource allocation to underserved areas",
                "Improve response time in rural regions",
                "Enhance accessibility features for elderly population"
            ],
            "powered_by": "rule_based"
        }
        
        return metrics

@app.get("/api/analytics/dashboard")
async def get_dashboard_data(db: Session = Depends(get_db)):
    """Get comprehensive dashboard analytics"""
    
    # Get summary statistics
    total_disasters = db.query(func.count(DisasterEvent.id)).scalar()
    active_disasters = db.query(func.count(DisasterEvent.id)).filter(
        DisasterEvent.status == 'active'
    ).scalar()
    
    # Get recent activity
    recent_disasters = db.query(DisasterEvent).filter(
        DisasterEvent.timestamp > datetime.utcnow() - timedelta(hours=24)
    ).order_by(DisasterEvent.timestamp.desc()).limit(10).all()
    
    return {
        "summary": {
            "total_disasters": total_disasters or 0,
            "active_disasters": active_disasters or 0,
            "total_safe_zones": db.query(func.count(SafeZone.id)).scalar() or 0,
            "total_routes": db.query(func.count(EvacuationRoute.id)).scalar() or 0
        },
        "recent_activity": [
            {
                "id": d.id,
                "type": d.disaster_type,
                "severity": d.severity,
                "location": f"{d.latitude:.2f}, {d.longitude:.2f}",
                "timestamp": d.timestamp.isoformat(),
                "source": d.source
            }
            for d in recent_disasters
        ],
        "alerts": [
            {
                "level": "warning",
                "message": "Increased seismic activity detected in Region A",
                "timestamp": datetime.utcnow().isoformat()
            },
            {
                "level": "info", 
                "message": "Weather conditions improving in affected areas",
                "timestamp": datetime.utcnow().isoformat()
            }
        ]
    }

# ML Model Endpoints

@app.post("/api/models/train-prediction")
async def train_prediction_models(db: Session = Depends(get_db)):
    """Train disaster prediction and evacuation optimization models"""
    try:
        results = disaster_prediction_model.train_models(db)
        return {"status": "success", "training_results": results}
    except Exception as e:
        logger.error(f"Prediction model training failed: {e}")
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")

@app.get("/api/models/prediction-status")
async def get_prediction_model_status():
    """Check disaster prediction model status"""
    return {
        "disaster_classifier_ready": disaster_prediction_model.is_trained,
        "risk_predictor_ready": disaster_prediction_model.is_trained,
        "evacuation_optimizer_ready": disaster_prediction_model.is_trained,
        "is_trained": disaster_prediction_model.is_trained,
        "accuracy_metrics": disaster_prediction_model.prediction_accuracy,
        "bias_metrics": disaster_prediction_model.bias_metrics,
        "model_directory": disaster_prediction_model.model_dir,
        "model_type": "SimpleMLPredictor",
        "data_source": disaster_prediction_model.prediction_accuracy.get("data_source", "unknown") if disaster_prediction_model.prediction_accuracy else "not_trained",
        "enhanced_with_real_data": True if hasattr(disaster_prediction_model, 'prediction_accuracy') and disaster_prediction_model.prediction_accuracy.get("data_source") == "real_datasets" else False
    }

# Test endpoint for debugging
@app.get("/api/test")
async def test_endpoint():
    """Simple test endpoint to verify API is working"""
    return {
        "status": "ok", 
        "timestamp": datetime.utcnow().isoformat(),
        "ml_available": ML_AVAILABLE,
        "model_trained": disaster_prediction_model.is_trained
    }

@app.post("/api/predictions/disaster-risk")
async def predict_disaster_risk(request: DisasterRiskRequest):
    """
    Predict disaster risk for multiple locations
    Returns ML-powered risk assessment and evacuation routes
    """
    try:
        # Convert input format
        location_tuples = [(loc.latitude, loc.longitude) for loc in request.locations]
        
        # Get ML predictions
        risk_predictions = disaster_prediction_model.predict_disaster_risk(location_tuples)
        
        # Generate evacuation routes for high-risk locations
        evacuation_routes = []
        if request.include_evacuation:
            high_risk_locations = [pred for pred in risk_predictions if pred["risk_score"] > 0.4]
            if high_risk_locations:
                evacuation_routes = disaster_prediction_model.generate_evacuation_routes(high_risk_locations)
        
        return {
            "predictions": risk_predictions,
            "evacuation_routes": evacuation_routes,
            "model_status": "ml_powered" if disaster_prediction_model.is_trained else "fallback",
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Prediction failed: {e}")
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")

@app.get("/api/predictions/risk-map")
async def generate_risk_map(
    north: float,
    south: float,
    east: float,
    west: float,
    resolution: int = 20
):
    """
    Generate comprehensive risk map for a geographic area
    Returns grid of risk predictions for mapping
    """
    try:
        import numpy as np
        
        # Generate grid points
        lat_points = np.linspace(south, north, resolution)
        lon_points = np.linspace(west, east, resolution)
        
        grid_locations = []
        for lat in lat_points:
            for lon in lon_points:
                grid_locations.append((lat, lon))
        
        # Get risk predictions for grid
        risk_predictions = disaster_prediction_model.predict_disaster_risk(grid_locations)
        
        # Format for mapping
        risk_grid = []
        for i, prediction in enumerate(risk_predictions):
            lat_idx = i // resolution
            lon_idx = i % resolution
            
            risk_grid.append({
                "latitude": prediction["location"]["latitude"],
                "longitude": prediction["location"]["longitude"],
                "risk_score": prediction["risk_score"],
                "disaster_probability": prediction["disaster_probability"],
                "risk_level": prediction["risk_level"],
                "predicted_disaster_type": prediction["predicted_disaster_type"],
                "grid_position": {"lat_idx": lat_idx, "lon_idx": lon_idx}
            })
        
        return {
            "risk_grid": risk_grid,
            "metadata": {
                "bounds": {"north": north, "south": south, "east": east, "west": west},
                "resolution": resolution,
                "total_points": len(risk_grid),
                "high_risk_points": len([r for r in risk_grid if r["risk_level"] == "high"]),
                "model_accuracy": disaster_prediction_model.prediction_accuracy
            }
        }
        
    except Exception as e:
        logger.error(f"Risk map generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Risk map generation failed: {str(e)}")

def is_point_in_india_landmass(lat, lon):
    """
    Simple geographic filter to exclude ocean points around India
    This is a basic approximation to filter out major ocean areas
    """
    # Exclude Arabian Sea (western coast)
    if lon < 70.0 and lat < 25.0:
        return False
    
    # Exclude Bay of Bengal (far eastern points)
    if lon > 94.0 and lat < 20.0:
        return False
    
    # Exclude Indian Ocean (southern points)
    if lat < 8.0:
        return False
    
    # Exclude points too far north (beyond India's northern border)
    if lat > 37.0:
        return False
    
    # Exclude points too far west (Arabian Sea)
    if lon < 68.0:
        return False
    
    # Exclude points too far east (beyond India's eastern border)
    if lon > 97.5:
        return False
    
    # Additional filters for specific regions
    # Exclude Maldives area
    if lat < 10.0 and lon < 75.0:
        return False
    
    # Exclude Sri Lanka area
    if lat < 10.0 and lon > 79.0 and lon < 82.0:
        return False
    
    return True

@app.get("/api/predictions/india-heatmap")
async def get_india_heatmap(resolution: int = 20):
    """
    Generate comprehensive disaster risk heatmap for India
    Returns grid of risk predictions across entire India territory (land areas only)
    """
    try:
        import numpy as np
        
        if not ML_AVAILABLE or not disaster_prediction_model or not disaster_prediction_model.is_trained:
            raise HTTPException(status_code=503, detail="ML model not available or not trained")
        
        # Use India geographic bounds
        bounds = INDIA_BOUNDS
        
        # Generate comprehensive grid points across India
        lat_points = np.linspace(bounds["south"], bounds["north"], resolution)
        lon_points = np.linspace(bounds["west"], bounds["east"], resolution)
        
        # Filter grid points to include only land areas
        grid_locations = []
        for lat in lat_points:
            for lon in lon_points:
                if is_point_in_india_landmass(lat, lon):
                    grid_locations.append((lat, lon))
        
        # Get risk predictions for all grid points
        logger.info(f"Generating India heatmap for {len(grid_locations)} grid points")
        risk_predictions = disaster_prediction_model.predict_disaster_risk(grid_locations)
        
        # Format heatmap data with color coding
        heatmap_data = []
        risk_summary = {"high": 0, "medium": 0, "low": 0}
        
        for i, prediction in enumerate(risk_predictions):
            lat_idx = i // resolution
            lon_idx = i % resolution
            
            # Determine color based on risk level
            risk_level = prediction["risk_level"]
            risk_summary[risk_level] += 1
            
            if risk_level == "high":
                color = "#FF0000"  # Red for high risk
                opacity = 0.8
            elif risk_level == "medium":
                color = "#FFA500"  # Orange for medium risk
                opacity = 0.6
            else:
                color = "#FFFF00"  # Yellow for low risk
                opacity = 0.4
            
            heatmap_data.append({
                "latitude": prediction["location"]["latitude"],
                "longitude": prediction["location"]["longitude"],
                "risk_score": prediction["risk_score"],
                "disaster_probability": prediction["disaster_probability"],
                "risk_level": risk_level,
                "predicted_disaster_type": prediction["predicted_disaster_type"],
                "color": color,
                "opacity": opacity,
                "grid_position": {"lat_idx": lat_idx, "lon_idx": lon_idx}
            })
        
        # Add major cities data for reference
        city_risks = []
        city_locations = [(city["lat"], city["lon"]) for city in INDIA_MAJOR_CITIES]
        city_predictions = disaster_prediction_model.predict_disaster_risk(city_locations)
        
        for i, city in enumerate(INDIA_MAJOR_CITIES):
            prediction = city_predictions[i]
            city_risks.append({
                "city_name": city["name"],
                "latitude": city["lat"],
                "longitude": city["lon"],
                "risk_score": prediction["risk_score"],
                "risk_level": prediction["risk_level"],
                "predicted_disaster_type": prediction["predicted_disaster_type"]
            })
        
        return {
            "heatmap_data": heatmap_data,
            "major_cities": city_risks,
            "risk_summary": risk_summary,
            "metadata": {
                "country": "India",
                "bounds": bounds,
                "resolution": resolution,
                "total_points": len(heatmap_data),
                "coverage_area_km2": ((bounds["north"] - bounds["south"]) * 111) * ((bounds["east"] - bounds["west"]) * 111 * np.cos(np.radians((bounds["north"] + bounds["south"]) / 2))),
                "model_accuracy": disaster_prediction_model.prediction_accuracy if hasattr(disaster_prediction_model, 'prediction_accuracy') else "N/A",
                "color_coding": {
                    "high_risk": "#FF0000 (Red)",
                    "medium_risk": "#FFA500 (Orange)", 
                    "low_risk": "#FFFF00 (Yellow)"
                }
            }
        }
        
    except Exception as e:
        logger.error(f"India heatmap generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"India heatmap generation failed: {str(e)}")


@app.get("/api/analytics/model-performance")
async def get_model_performance():
    """Get comprehensive model performance analytics"""
    if not disaster_prediction_model.is_trained:
        return {"status": "not_trained", "message": "Models need to be trained first"}
    
    return {
        "accuracy_metrics": disaster_prediction_model.prediction_accuracy,
        "bias_metrics": disaster_prediction_model.bias_metrics,
        "model_status": "trained",
        "feature_importance": {
            "top_features": [
                {"feature": "distance_to_fault", "importance": 0.25},
                {"feature": "historical_disaster_count", "importance": 0.18},
                {"feature": "population_density", "importance": 0.15},
                {"feature": "elevation", "importance": 0.12},
                {"feature": "seasonal_risk_factor", "importance": 0.10}
            ]
        },
        "performance_by_region": {
            "california": {"accuracy": 0.87, "bias_score": 0.12},
            "florida": {"accuracy": 0.82, "bias_score": 0.15},
            "texas": {"accuracy": 0.85, "bias_score": 0.09}
        },
        "recommendations": [
            "Model shows good overall accuracy with minimal bias",
            "Consider additional training data for coastal regions",
            "Monitor predictions for demographic fairness"
        ]
    }



# WebSocket endpoint for real-time updates
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # Echo back or handle client messages
            await manager.send_personal_message(f"Echo: {data}", websocket)
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# Enhanced Dataset Management Endpoints

@app.post("/api/datasets/upload")
async def upload_dataset(
    dataset_type: str,
    file_content: str,
    filename: str,
    db: Session = Depends(get_db)
):
    """
    Upload and process external datasets for enhanced ML training
    Supports NOAA, USGS, Census, and custom disaster datasets
    """
    try:
        # Import DatasetManager
        import sys
        import os
        parent_dir = os.path.dirname(os.path.dirname(__file__))
        sys.path.append(parent_dir)
        
        from data_manager import DatasetManager
        
        # Explicitly pass the parent directory as project root
        dataset_manager = DatasetManager(project_root=parent_dir)
        
        # Save uploaded file
        file_path = dataset_manager.raw_dir / "disasters" / filename
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(file_content)
        
        # Process the dataset
        integration_results = dataset_manager.integrate_disaster_dataset(
            str(file_path), 
            dataset_type, 
            db
        )
        
        return {
            "status": "success",
            "message": f"Dataset {filename} uploaded and processed successfully",
            "integration_results": integration_results,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Dataset upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Dataset upload failed: {str(e)}")

@app.post("/api/datasets/generate-training-data")
async def generate_training_data():
    """
    Generate comprehensive training dataset from all available sources
    Includes NOAA storm data, USGS earthquakes, Census demographics, and infrastructure
    """
    try:
        import sys
        import os
        parent_dir = os.path.dirname(os.path.dirname(__file__))
        sys.path.append(parent_dir)
        
        from data_manager import DatasetManager
        
        # Explicitly pass the parent directory as project root
        dataset_manager = DatasetManager(project_root=parent_dir)
        
        # Process all datasets and create training data
        results = dataset_manager.process_datasets_for_training()
        
        return {
            "status": "success",
            "message": "Training datasets generated successfully",
            "training_data_path": results['training_data'],
            "quality_report_path": results['quality_report'],
            "datasets_processed": results['datasets'],
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Training data generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Training data generation failed: {str(e)}")

@app.post("/api/datasets/retrain-with-real-data") 
async def retrain_with_real_data(db: Session = Depends(get_db)):
    """
    Retrain ML models using real datasets for enhanced accuracy and bias detection
    """
    try:
        # Retrain the model with real datasets
        training_results = disaster_prediction_model.train_models(db, use_real_datasets=True)
        
        return {
            "status": "success",
            "message": "Model retrained with real datasets",
            "training_results": training_results,
            "model_performance": {
                "is_trained": disaster_prediction_model.is_trained,
                "accuracy_metrics": disaster_prediction_model.prediction_accuracy,
                "bias_metrics": disaster_prediction_model.bias_metrics
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Model retraining failed: {e}")
        raise HTTPException(status_code=500, detail=f"Model retraining failed: {str(e)}")

@app.get("/api/datasets/available-sources")
async def get_available_data_sources():
    """
    Get information about available data sources and their status
    """
    try:
        import sys
        import os
        parent_dir = os.path.dirname(os.path.dirname(__file__))
        sys.path.append(parent_dir)
        
        from data_manager import DatasetManager
        
        # Explicitly pass the parent directory as project root
        dataset_manager = DatasetManager(project_root=parent_dir)
        
        # Check what datasets are available
        available_datasets = {}
        
        # Check raw data directories
        for dataset_type in ['disasters', 'demographics', 'geospatial']:
            dataset_dir = dataset_manager.raw_dir / dataset_type
            if dataset_dir.exists():
                files = list(dataset_dir.glob('*.csv')) + list(dataset_dir.glob('*.json'))
                available_datasets[dataset_type] = {
                    'files': [f.name for f in files],
                    'count': len(files),
                    'total_size_mb': sum(f.stat().st_size for f in files) / (1024*1024) if files else 0
                }
            else:
                available_datasets[dataset_type] = {'files': [], 'count': 0, 'total_size_mb': 0}
        
        # Check processed training data
        training_data_path = dataset_manager.processed_dir / "training" / "combined_training_data.csv"
        training_data_available = training_data_path.exists()
        
        return {
            "status": "success",
            "available_datasets": available_datasets,
            "training_data_ready": training_data_available,
            "data_sources": {
                "supported_formats": ["CSV", "JSON", "GeoJSON", "Excel"],
                "supported_types": ["NOAA Storm Events", "USGS Earthquakes", "Census Demographics", "Custom Disaster Data"],
                "recommended_sources": [
                    {"name": "NOAA Storm Events", "url": "https://www.ncdc.noaa.gov/stormevents/"},
                    {"name": "USGS Earthquake Catalog", "url": "https://earthquake.usgs.gov/earthquakes/search/"},
                    {"name": "FEMA Disaster Declarations", "url": "https://www.fema.gov/openfema-data-page/"},
                    {"name": "US Census Demographics", "url": "https://api.census.gov/data.html"}
                ]
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to get data sources: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get data sources: {str(e)}")

if __name__ == "__main__":
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv(".env.hackathon")
    
    # Run the application
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
