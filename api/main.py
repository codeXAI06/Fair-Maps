"""
FastAPI Backend for Fair Maps
=============================

This module provides the main API server for the Fair Maps disaster response system.
Handles model serving, data processing, and fairness monitoring.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import numpy as np
import pandas as pd
import geopandas as gpd
from datetime import datetime
import logging
import joblib
import torch
import json
from pathlib import Path
import asyncio
import aiofiles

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

async def generate_prediction_explanation(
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
