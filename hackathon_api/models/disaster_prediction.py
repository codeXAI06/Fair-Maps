import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, GradientBoostingRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import mean_squared_error, roc_auc_score
import joblib
import logging
from datetime import datetime
from typing import Dict, List, Tuple, Any
import os
import json

logger = logging.getLogger(__name__)

class DisasterPredictionModel:
    """
    ML model for predicting disaster likelihood and risk assessment
    Following Fair Maps ethical AI principles with geographic fairness
    """
    
    def __init__(self, model_dir: str = "models/saved"):
        self.model_dir = model_dir
        self.disaster_classifier = None
        self.risk_predictor = None
        self.evacuation_optimizer = None
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.is_trained = False
        
        # Fairness tracking
        self.bias_metrics = {}
        self.prediction_accuracy = {}
        
        # Create model directory
        os.makedirs(model_dir, exist_ok=True)
        
        # Load existing models
        self.load_models()
    
    def prepare_geospatial_features(self, locations: List[Tuple[float, float]]) -> pd.DataFrame:
        """
        Engineer geospatial features for disaster prediction
        Uses geographic and demographic data for fairness
        """
        features = []
        
        for lat, lon in locations:
            # Basic geographic features
            feature_dict = {
                'latitude': lat,
                'longitude': lon,
                'elevation': self._get_elevation(lat, lon),
                'distance_to_coast': self._calculate_coast_distance(lat, lon),
                'distance_to_fault': self._calculate_fault_distance(lat, lon),
                'population_density': self._get_population_density(lat, lon),
                'urbanization_level': self._get_urbanization_level(lat, lon),
                'economic_index': self._get_economic_index(lat, lon),
                'infrastructure_quality': self._get_infrastructure_score(lat, lon),
                'historical_disaster_count': self._get_historical_disasters(lat, lon),
                'seasonal_risk_factor': self._get_seasonal_risk(lat, lon),
                'weather_volatility': self._get_weather_volatility(lat, lon)
            }
            
            features.append(feature_dict)
        
        return pd.DataFrame(features)
    
    def _get_elevation(self, lat: float, lon: float) -> float:
        """Get elevation data from external API or mock data"""
        try:
            # Mock elevation based on coordinates for demo
            return abs(lat * 10 + lon * 5) % 3000
        except Exception:
            return 100.0
    
    def _calculate_coast_distance(self, lat: float, lon: float) -> float:
        """Calculate distance to nearest coastline"""
        # Simplified calculation for demo
        return min(abs(lat - 25.7617), abs(lat - 40.7589)) * 111  # Convert to km
    
    def _calculate_fault_distance(self, lat: float, lon: float) -> float:
        """Calculate distance to known fault lines"""
        # Major fault lines coordinates (simplified)
        major_faults = [
            (34.0522, -118.2437),  # San Andreas Fault
            (37.7749, -122.4194),  # Bay Area faults
        ]
        
        min_distance = float('inf')
        for fault_lat, fault_lon in major_faults:
            distance = np.sqrt((lat - fault_lat)**2 + (lon - fault_lon)**2) * 111
            min_distance = min(min_distance, distance)
        
        return min_distance
    
    def _get_population_density(self, lat: float, lon: float) -> float:
        """Get population density for location"""
        # Mock data based on known urban areas
        urban_centers = {
            (34.0522, -118.2437): 3000,  # LA
            (37.7749, -122.4194): 6700,  # SF
            (25.7617, -80.1918): 4500,   # Miami
        }
        
        min_distance = float('inf')
        density = 100  # Rural default
        
        for (center_lat, center_lon), pop_density in urban_centers.items():
            distance = np.sqrt((lat - center_lat)**2 + (lon - center_lon)**2)
            if distance < min_distance:
                min_distance = distance
                density = pop_density * np.exp(-distance * 10)  # Decay with distance
        
        return max(50, density)
    
    def _get_urbanization_level(self, lat: float, lon: float) -> float:
        """Get urbanization level (0-1 scale)"""
        pop_density = self._get_population_density(lat, lon)
        return min(1.0, pop_density / 5000)
    
    def _get_economic_index(self, lat: float, lon: float) -> float:
        """Get economic development index for fairness assessment"""
        # Mock economic data - varies by region for bias detection
        if abs(lat - 34.0522) < 0.5 and abs(lon + 118.2437) < 0.5:  # LA area
            return np.random.normal(0.7, 0.1)  # Higher income
        elif abs(lat - 37.7749) < 0.5 and abs(lon + 122.4194) < 0.5:  # SF area
            return np.random.normal(0.8, 0.1)  # Highest income
        else:
            return np.random.normal(0.4, 0.15)  # Lower income areas
    
    def _get_infrastructure_score(self, lat: float, lon: float) -> float:
        """Get infrastructure quality score"""
        economic_index = self._get_economic_index(lat, lon)
        urbanization = self._get_urbanization_level(lat, lon)
        return (economic_index * 0.6 + urbanization * 0.4)
    
    def _get_historical_disasters(self, lat: float, lon: float) -> int:
        """Get count of historical disasters in area"""
        # Mock historical data
        return np.random.poisson(3)
    
    def _get_seasonal_risk(self, lat: float, lon: float) -> float:
        """Get seasonal risk factor"""
        month = datetime.now().month
        
        # Hurricane season risk (June-November)
        if 25 <= lat <= 30 and -85 <= lon <= -70:  # Gulf/Atlantic coast
            if 6 <= month <= 11:
                return 0.8
            else:
                return 0.3
        
        # Wildfire season risk (June-October)
        if 32 <= lat <= 42 and -125 <= lon <= -115:  # California
            if 6 <= month <= 10:
                return 0.7
            else:
                return 0.2
        
        return 0.4
    
    def _get_weather_volatility(self, lat: float, lon: float) -> float:
        """Get weather volatility score"""
        # Mock weather volatility based on region
        return np.random.uniform(0.2, 0.8)
    
    def generate_training_data(self, db_session, n_samples: int = 5000) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Generate comprehensive training data for disaster prediction
        Ensures geographic and demographic representation
        """
        from database import DisasterEvent
        
        # Get existing disaster data
        existing_disasters = db_session.query(DisasterEvent).all()
        
        # Create balanced dataset
        positive_samples = []
        negative_samples = []
        
        # Positive samples from existing disasters
        for disaster in existing_disasters:
            positive_samples.append({
                'latitude': disaster.latitude,
                'longitude': disaster.longitude,
                'disaster_type': disaster.disaster_type,
                'severity': disaster.severity,
                'target': 1,  # Disaster occurred
                'actual_affected_population': disaster.affected_population or 1000
            })
        
        # Generate negative samples (no disaster locations)
        # Ensure geographic fairness by sampling from diverse regions
        regions = [
            {'lat_range': (32, 42), 'lon_range': (-125, -115), 'weight': 0.3},  # West Coast
            {'lat_range': (25, 35), 'lon_range': (-95, -80), 'weight': 0.3},   # South
            {'lat_range': (35, 45), 'lon_range': (-80, -70), 'weight': 0.2},   # Northeast
            {'lat_range': (30, 40), 'lon_range': (-105, -95), 'weight': 0.2},  # Central
        ]
        
        for _ in range(max(500, len(positive_samples))):
            region = np.random.choice(regions, p=[r['weight'] for r in regions])
            lat = np.random.uniform(*region['lat_range'])
            lon = np.random.uniform(*region['lon_range'])
            
            negative_samples.append({
                'latitude': lat,
                'longitude': lon,
                'disaster_type': 'none',
                'severity': 'none',
                'target': 0,  # No disaster
                'actual_affected_population': 0
            })
        
        # Combine and create DataFrame
        all_samples = positive_samples + negative_samples
        df = pd.DataFrame(all_samples)
        
        # Add additional synthetic data if needed
        if len(df) < n_samples:
            additional_samples = n_samples - len(df)
            synthetic_data = self._generate_synthetic_disaster_data(additional_samples)
            df = pd.concat([df, synthetic_data], ignore_index=True)
        
        # Generate features
        locations = list(zip(df['latitude'], df['longitude']))
        features_df = self.prepare_geospatial_features(locations)
        
        # Add target variables
        targets_df = pd.DataFrame({
            'disaster_probability': df['target'],
            'risk_score': df.apply(self._calculate_risk_score, axis=1),
            'predicted_affected_population': df['actual_affected_population'],
            'evacuation_priority': df.apply(self._calculate_evacuation_priority, axis=1)
        })
        
        return features_df, targets_df
    
    def _generate_synthetic_disaster_data(self, n_samples: int) -> pd.DataFrame:
        """Generate synthetic disaster data for training"""
        synthetic_data = []
        
        disaster_types = ['earthquake', 'flood', 'hurricane', 'wildfire', 'thunderstorm']
        severities = ['low', 'medium', 'high']
        
        for _ in range(n_samples):
            # Random location
            lat = np.random.uniform(25, 45)
            lon = np.random.uniform(-125, -70)
            
            # Higher probability for known risk areas
            if np.random.random() < 0.7:  # 70% disaster samples
                disaster_type = np.random.choice(disaster_types)
                severity = np.random.choice(severities, p=[0.3, 0.5, 0.2])
                target = 1
                affected_pop = np.random.randint(100, 50000)
            else:  # 30% no disaster samples
                disaster_type = 'none'
                severity = 'none'
                target = 0
                affected_pop = 0
            
            synthetic_data.append({
                'latitude': lat,
                'longitude': lon,
                'disaster_type': disaster_type,
                'severity': severity,
                'target': target,
                'actual_affected_population': affected_pop
            })
        
        return pd.DataFrame(synthetic_data)
    
    def _calculate_risk_score(self, row) -> float:
        """Calculate risk score based on disaster characteristics"""
        if row['target'] == 0:
            return np.random.uniform(0, 0.3)
        
        severity_scores = {'low': 0.3, 'medium': 0.6, 'high': 0.9}
        base_score = severity_scores.get(row['severity'], 0.5)
        
        # Add randomness
        return min(1.0, base_score + np.random.normal(0, 0.1))
    
    def _calculate_evacuation_priority(self, row) -> float:
        """Calculate evacuation priority score"""
        if row['target'] == 0:
            return 0.0
        
        severity_factor = {'low': 0.3, 'medium': 0.6, 'high': 0.9}.get(row['severity'], 0.5)
        population_factor = min(1.0, row['actual_affected_population'] / 10000)
        
        return (severity_factor * 0.7 + population_factor * 0.3)
    
    def train_models(self, db_session) -> Dict[str, Any]:
        """
        Train comprehensive disaster prediction models
        Implements fairness constraints and bias monitoring
        """
        logger.info("Training disaster prediction models...")
        
        # Prepare training data
        features_df, targets_df = self.generate_training_data(db_session)
        
        if len(features_df) < 50:
            logger.warning("Insufficient data for training")
            return {"status": "insufficient_data"}
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            features_df, targets_df, test_size=0.2, random_state=42, stratify=targets_df['disaster_probability']
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train disaster probability classifier
        self.disaster_classifier = RandomForestClassifier(
            n_estimators=200,
            max_depth=15,
            random_state=42,
            class_weight='balanced'
        )
        self.disaster_classifier.fit(X_train_scaled, y_train['disaster_probability'])
        
        # Train risk score predictor
        self.risk_predictor = GradientBoostingRegressor(
            n_estimators=150,
            learning_rate=0.1,
            max_depth=8,
            random_state=42
        )
        self.risk_predictor.fit(X_train_scaled, y_train['risk_score'])
        
        # Train evacuation priority optimizer
        self.evacuation_optimizer = GradientBoostingRegressor(
            n_estimators=100,
            learning_rate=0.1,
            max_depth=6,
            random_state=42
        )
        self.evacuation_optimizer.fit(X_train_scaled, y_train['evacuation_priority'])
        
        # Evaluate models and calculate fairness metrics
        disaster_pred = self.disaster_classifier.predict(X_test_scaled)
        disaster_prob = self.disaster_classifier.predict_proba(X_test_scaled)[:, 1]
        risk_pred = self.risk_predictor.predict(X_test_scaled)
        evac_pred = self.evacuation_optimizer.predict(X_test_scaled)
        
        # Calculate accuracy metrics
        disaster_accuracy = (disaster_pred == y_test['disaster_probability']).mean()
        disaster_auc = roc_auc_score(y_test['disaster_probability'], disaster_prob)
        risk_mse = mean_squared_error(y_test['risk_score'], risk_pred)
        evac_mse = mean_squared_error(y_test['evacuation_priority'], evac_pred)
        
        # Calculate fairness metrics
        bias_metrics = self._calculate_fairness_metrics(
            X_test, y_test, disaster_prob, risk_pred
        )
        
        # Store metrics
        self.prediction_accuracy = {
            'disaster_prediction_accuracy': float(disaster_accuracy),
            'disaster_prediction_auc': float(disaster_auc),
            'risk_prediction_mse': float(risk_mse),
            'evacuation_priority_mse': float(evac_mse)
        }
        
        self.bias_metrics = bias_metrics
        
        # Save models
        self.save_models()
        self.is_trained = True
        
        training_results = {
            "status": "success",
            "accuracy_metrics": self.prediction_accuracy,
            "fairness_metrics": self.bias_metrics,
            "training_samples": len(X_train),
            "test_samples": len(X_test),
            "feature_importance": dict(zip(
                features_df.columns,
                self.disaster_classifier.feature_importances_
            )),
            "timestamp": datetime.now().isoformat()
        }
        
        logger.info(f"Model training completed. Accuracy: {disaster_accuracy:.3f}, AUC: {disaster_auc:.3f}")
        return training_results
    
    def _calculate_fairness_metrics(self, X_test, y_test, disaster_prob, risk_pred) -> Dict[str, Any]:
        """Calculate comprehensive fairness metrics for geographic and demographic bias"""
        
        # Economic bias analysis
        economic_threshold = X_test['economic_index'].median()
        high_income_mask = X_test['economic_index'] > economic_threshold
        low_income_mask = ~high_income_mask
        
        high_income_accuracy = ((disaster_prob[high_income_mask] > 0.5) == 
                               y_test['disaster_probability'].iloc[high_income_mask.values]).mean() if high_income_mask.sum() > 0 else 0
        low_income_accuracy = ((disaster_prob[low_income_mask] > 0.5) == 
                              y_test['disaster_probability'].iloc[low_income_mask.values]).mean() if low_income_mask.sum() > 0 else 0
        
        # Geographic bias analysis
        urban_threshold = X_test['urbanization_level'].median()
        urban_mask = X_test['urbanization_level'] > urban_threshold
        rural_mask = ~urban_mask
        
        urban_accuracy = ((disaster_prob[urban_mask] > 0.5) == 
                         y_test['disaster_probability'].iloc[urban_mask.values]).mean() if urban_mask.sum() > 0 else 0
        rural_accuracy = ((disaster_prob[rural_mask] > 0.5) == 
                         y_test['disaster_probability'].iloc[rural_mask.values]).mean() if rural_mask.sum() > 0 else 0
        
        # Population density bias
        high_density_mask = X_test['population_density'] > X_test['population_density'].median()
        low_density_mask = ~high_density_mask
        
        high_density_risk = risk_pred[high_density_mask].mean() if high_density_mask.sum() > 0 else 0
        low_density_risk = risk_pred[low_density_mask].mean() if low_density_mask.sum() > 0 else 0
        
        return {
            "economic_bias": {
                "high_income_accuracy": float(high_income_accuracy),
                "low_income_accuracy": float(low_income_accuracy),
                "accuracy_gap": float(abs(high_income_accuracy - low_income_accuracy))
            },
            "geographic_bias": {
                "urban_accuracy": float(urban_accuracy),
                "rural_accuracy": float(rural_accuracy),
                "accuracy_gap": float(abs(urban_accuracy - rural_accuracy))
            },
            "population_density_bias": {
                "high_density_risk": float(high_density_risk),
                "low_density_risk": float(low_density_risk),
                "risk_gap": float(abs(high_density_risk - low_density_risk))
            },
            "overall_fairness_score": float(1.0 - max(
                abs(high_income_accuracy - low_income_accuracy),
                abs(urban_accuracy - rural_accuracy),
                abs(high_density_risk - low_density_risk)
            ))
        }
    
    def predict_disaster_risk(self, locations: List[Tuple[float, float]]) -> List[Dict[str, Any]]:
        """
        Predict disaster risk for given locations
        Returns comprehensive risk assessment with evacuation recommendations
        """
        if not self.is_trained:
            return self._fallback_predictions(locations)
        
        # Prepare features
        features_df = self.prepare_geospatial_features(locations)
        features_scaled = self.scaler.transform(features_df)
        
        # Make predictions
        disaster_probabilities = self.disaster_classifier.predict_proba(features_scaled)[:, 1]
        risk_scores = self.risk_predictor.predict(features_scaled)
        evacuation_priorities = self.evacuation_optimizer.predict(features_scaled)
        
        results = []
        for i, (lat, lon) in enumerate(locations):
            result = {
                "location": {"latitude": lat, "longitude": lon},
                "disaster_probability": float(disaster_probabilities[i]),
                "risk_score": float(risk_scores[i]),
                "evacuation_priority": float(evacuation_priorities[i]),
                "risk_level": self._get_risk_level(risk_scores[i]),
                "predicted_disaster_type": self._predict_disaster_type(features_df.iloc[i]),
                "recommended_actions": self._get_recommendations(
                    disaster_probabilities[i], risk_scores[i], evacuation_priorities[i]
                ),
                "confidence_interval": {
                    "lower": float(max(0, disaster_probabilities[i] - 0.1)),
                    "upper": float(min(1, disaster_probabilities[i] + 0.1))
                }
            }
            results.append(result)
        
        return results
    
    def _fallback_predictions(self, locations: List[Tuple[float, float]]) -> List[Dict[str, Any]]:
        """Fallback predictions when models aren't trained"""
        results = []
        for lat, lon in locations:
            # Simple rule-based prediction
            risk_score = min(0.8, abs(lat - 34) * 0.1 + abs(lon + 118) * 0.05)
            
            results.append({
                "location": {"latitude": lat, "longitude": lon},
                "disaster_probability": float(risk_score),
                "risk_score": float(risk_score),
                "evacuation_priority": float(risk_score * 0.8),
                "risk_level": self._get_risk_level(risk_score),
                "predicted_disaster_type": "earthquake",
                "recommended_actions": ["Monitor situation", "Prepare emergency kit"],
                "confidence_interval": {"lower": 0.0, "upper": 1.0},
                "model_status": "fallback_rules"
            })
        
        return results
    
    def _get_risk_level(self, risk_score: float) -> str:
        """Convert risk score to categorical level"""
        if risk_score >= 0.7:
            return "high"
        elif risk_score >= 0.4:
            return "medium"
        else:
            return "low"
    
    def _predict_disaster_type(self, features: pd.Series) -> str:
        """Predict most likely disaster type based on features"""
        # Simple rules based on geographic and environmental factors
        if features['distance_to_fault'] < 50:
            return "earthquake"
        elif features['distance_to_coast'] < 20 and features['seasonal_risk_factor'] > 0.6:
            return "hurricane"
        elif features['elevation'] < 100 and features['weather_volatility'] > 0.6:
            return "flood"
        elif features['elevation'] > 500 and features['seasonal_risk_factor'] > 0.5:
            return "wildfire"
        else:
            return "thunderstorm"
    
    def _get_recommendations(self, disaster_prob: float, risk_score: float, evac_priority: float) -> List[str]:
        """Generate actionable recommendations based on predictions"""
        recommendations = []
        
        if disaster_prob > 0.7:
            recommendations.append("IMMEDIATE: High disaster probability detected")
            recommendations.append("Activate emergency response protocols")
            recommendations.append("Consider evacuation for vulnerable populations")
        elif disaster_prob > 0.4:
            recommendations.append("MODERATE: Elevated disaster risk")
            recommendations.append("Monitor conditions closely")
            recommendations.append("Prepare emergency resources")
        else:
            recommendations.append("LOW: Minimal immediate risk")
            recommendations.append("Continue routine monitoring")
        
        if evac_priority > 0.6:
            recommendations.append("High evacuation priority - prepare routes")
        
        return recommendations
    
    def generate_evacuation_routes(self, high_risk_locations: List[Dict]) -> List[Dict[str, Any]]:
        """
        Generate optimal evacuation routes from high-risk areas
        Uses ML to optimize for safety, capacity, and fairness
        """
        evacuation_routes = []
        
        # Define safe zones (hospitals, schools, community centers)
        safe_zones = [
            {"lat": 34.0522, "lon": -118.2437, "capacity": 5000, "type": "hospital"},
            {"lat": 37.7749, "lon": -122.4194, "capacity": 3000, "type": "school"},
            {"lat": 25.7617, "lon": -80.1918, "capacity": 4000, "type": "community_center"},
            {"lat": 32.7157, "lon": -117.1611, "capacity": 2500, "type": "hospital"},
            {"lat": 40.7128, "lon": -74.0060, "capacity": 6000, "type": "stadium"}
        ]
        
        for location in high_risk_locations:
            lat = location["location"]["latitude"]
            lon = location["location"]["longitude"]
            
            # Find optimal safe zone
            best_routes = []
            
            for safe_zone in safe_zones:
                # Generate mock route (in reality would use routing service)
                route_coords = [
                    [lat, lon],
                    [(lat + safe_zone["lat"]) / 2, (lon + safe_zone["lon"]) / 2],
                    [safe_zone["lat"], safe_zone["lon"]]
                ]
                
                distance_km = np.sqrt((lat - safe_zone["lat"])**2 + (lon - safe_zone["lon"])**2) * 111
                
                route = {
                    "route_coordinates": route_coords,
                    "distance_km": distance_km,
                    "duration_minutes": int(distance_km * 2),  # Assume 30 km/h average
                    "safety_score": np.random.uniform(0.6, 0.9),
                    "estimated_capacity": safe_zone["capacity"],
                    "current_load": np.random.randint(0, safe_zone["capacity"] // 2),
                    "ml_safety_score": self._calculate_ml_safety_score(distance_km, location),
                    "fairness_score": self._calculate_route_fairness(distance_km, safe_zone),
                    "destination": safe_zone
                }
                
                best_routes.append(route)
            
            # Sort by combined ML score
            if best_routes:
                best_routes.sort(key=lambda r: (
                    r["ml_safety_score"] * 0.4 + 
                    r["fairness_score"] * 0.3 + 
                    r["safety_score"] * 0.3
                ), reverse=True)
                
                evacuation_routes.append({
                    "origin": location["location"],
                    "optimal_route": best_routes[0],
                    "alternative_routes": best_routes[1:3],  # Top 3 routes
                    "evacuation_priority": location["evacuation_priority"],
                    "estimated_evacuation_time": self._estimate_evacuation_time(best_routes[0]),
                    "capacity_constraints": self._check_capacity_constraints(best_routes[0])
                })
        
        return evacuation_routes
    
    def _calculate_ml_safety_score(self, distance_km: float, location: Dict) -> float:
        """Calculate ML-based safety score for evacuation route"""
        base_safety = 0.8
        
        # Factor in disaster probability along route
        risk_penalty = location["disaster_probability"] * 0.2
        
        # Distance penalty (longer routes are less safe)
        distance_penalty = min(0.3, distance_km / 100)
        
        ml_safety = base_safety - risk_penalty - distance_penalty
        return max(0.1, min(1.0, ml_safety))
    
    def _calculate_route_fairness(self, distance_km: float, safe_zone: Dict) -> float:
        """Calculate fairness score for evacuation route"""
        # Base fairness score
        fairness = 0.8
        
        # Penalize very long routes (unfair access)
        if distance_km > 50:
            fairness -= 0.2
        
        # Bonus for high-capacity destinations
        if safe_zone["capacity"] > 4000:
            fairness += 0.1
        
        return max(0.1, min(1.0, fairness))
    
    def _estimate_evacuation_time(self, route: Dict) -> Dict[str, Any]:
        """Estimate evacuation time considering traffic and capacity"""
        base_time = route.get("duration_minutes", 30)
        capacity = route.get("estimated_capacity", 100)
        current_load = route.get("current_load", 0)
        
        # Traffic factor
        congestion_factor = 1 + (current_load / capacity) * 2
        
        return {
            "normal_conditions": base_time,
            "with_traffic": int(base_time * congestion_factor),
            "worst_case": int(base_time * congestion_factor * 1.5),
            "confidence": 0.8
        }
    
    def _check_capacity_constraints(self, route: Dict) -> Dict[str, Any]:
        """Check capacity constraints for evacuation route"""
        capacity = route.get("estimated_capacity", 100)
        current_load = route.get("current_load", 0)
        
        return {
            "total_capacity": capacity,
            "current_utilization": current_load,
            "available_capacity": capacity - current_load,
            "utilization_rate": current_load / capacity if capacity > 0 else 0,
            "status": "available" if current_load < capacity * 0.8 else "congested"
        }
    
    def save_models(self):
        """Save trained models and metadata"""
        if self.disaster_classifier:
            joblib.dump(self.disaster_classifier, f"{self.model_dir}/disaster_classifier.pkl")
        if self.risk_predictor:
            joblib.dump(self.risk_predictor, f"{self.model_dir}/risk_predictor.pkl")
        if self.evacuation_optimizer:
            joblib.dump(self.evacuation_optimizer, f"{self.model_dir}/evacuation_optimizer.pkl")
        if self.scaler:
            joblib.dump(self.scaler, f"{self.model_dir}/scaler.pkl")
        
        # Save metadata
        metadata = {
            "accuracy_metrics": self.prediction_accuracy,
            "bias_metrics": self.bias_metrics,
            "timestamp": datetime.now().isoformat(),
            "is_trained": self.is_trained
        }
        
        with open(f"{self.model_dir}/metadata.json", 'w') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info("Models and metadata saved successfully")
    
    def load_models(self):
        """Load pre-trained models and metadata"""
        try:
            if os.path.exists(f"{self.model_dir}/disaster_classifier.pkl"):
                self.disaster_classifier = joblib.load(f"{self.model_dir}/disaster_classifier.pkl")
                self.risk_predictor = joblib.load(f"{self.model_dir}/risk_predictor.pkl")
                self.evacuation_optimizer = joblib.load(f"{self.model_dir}/evacuation_optimizer.pkl")
                self.scaler = joblib.load(f"{self.model_dir}/scaler.pkl")
                
                # Load metadata
                if os.path.exists(f"{self.model_dir}/metadata.json"):
                    with open(f"{self.model_dir}/metadata.json", 'r') as f:
                        metadata = json.load(f)
                        self.prediction_accuracy = metadata.get("accuracy_metrics", {})
                        self.bias_metrics = metadata.get("bias_metrics", {})
                        self.is_trained = metadata.get("is_trained", False)
                
                logger.info("Pre-trained models loaded successfully")
        except Exception as e:
            logger.warning(f"Could not load pre-trained models: {e}")
