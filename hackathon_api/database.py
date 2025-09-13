from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

# Database setup
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./fair_maps.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Database Models
class DisasterEvent(Base):
    __tablename__ = "disaster_events"
    
    id = Column(Integer, primary_key=True, index=True)
    disaster_type = Column(String, index=True)  # earthquake, flood, hurricane, wildfire, etc.
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    severity = Column(String)  # low, medium, high, critical
    description = Column(Text)
    source = Column(String)  # twitter, weather_api, manual, etc.
    external_id = Column(String)  # tweet_id, weather_alert_id, etc.
    timestamp = Column(DateTime, default=datetime.utcnow)
    affected_population = Column(Integer, default=0)
    status = Column(String, default='active')  # active, resolved, monitoring

class WeatherData(Base):
    __tablename__ = "weather_data"
    
    id = Column(Integer, primary_key=True, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    temperature = Column(Float)
    humidity = Column(Float)
    wind_speed = Column(Float)
    wind_direction = Column(Float)
    pressure = Column(Float)
    weather_condition = Column(String)
    description = Column(String)
    visibility = Column(Float)
    uv_index = Column(Float)
    timestamp = Column(DateTime, default=datetime.utcnow)

class PopulationData(Base):
    __tablename__ = "population_data"
    
    id = Column(Integer, primary_key=True, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    population_density = Column(Integer)  # people per km²
    area_name = Column(String)
    area_type = Column(String)  # urban, suburban, rural
    total_population = Column(Integer)
    vulnerable_population = Column(Integer)  # elderly, disabled, children
    last_updated = Column(DateTime, default=datetime.utcnow)

class EvacuationRoute(Base):
    __tablename__ = "evacuation_routes"
    
    id = Column(Integer, primary_key=True, index=True)
    start_lat = Column(Float, nullable=False)
    start_lng = Column(Float, nullable=False)
    end_lat = Column(Float, nullable=False)
    end_lng = Column(Float, nullable=False)
    route_coordinates = Column(Text)  # JSON string of coordinates
    distance_km = Column(Float)
    estimated_time_minutes = Column(Integer)
    route_type = Column(String)  # driving, walking, cycling
    safety_score = Column(Float, default=1.0)  # 0-1, 1 being safest
    capacity = Column(Integer)  # estimated people capacity
    disaster_event_id = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)

class SafeZone(Base):
    __tablename__ = "safe_zones"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    capacity = Column(Integer)
    zone_type = Column(String)  # shelter, hospital, emergency_center
    contact_info = Column(String)
    facilities = Column(Text)  # JSON string of available facilities
    is_active = Column(Boolean, default=True)
    last_verified = Column(DateTime, default=datetime.utcnow)

# Create tables
def create_tables():
    Base.metadata.create_all(bind=engine)

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
