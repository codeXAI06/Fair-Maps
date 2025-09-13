# Fair Maps - Hackathon Prototype Backend

## Overview
This is a simplified but fully functional backend for the Fair Maps disaster response system, designed for hackathon demonstration with real data sources and working features.

## Key Features
- Real-time disaster data from Twitter API
- Weather data integration
- Population density mapping
- Dynamic evacuation route calculation
- SQLite database for fast setup
- RESTful API endpoints
- Real-time WebSocket updates

## Tech Stack
- **Framework**: FastAPI
- **Database**: SQLite (for easy setup)
- **External APIs**: 
  - Twitter API v2 (disaster monitoring)
  - OpenWeatherMap API (weather data)
  - OpenRouteService API (routing)
- **Real-time**: WebSocket connections
- **Data Processing**: Pandas, GeoPandas

## Quick Start
1. Install dependencies: `pip install -r requirements.txt`
2. Set up environment variables in `.env`
3. Run: `uvicorn api.main:app --reload`
4. Access API docs: http://localhost:8000/docs
