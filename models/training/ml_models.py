"""
Machine Learning Models for Fair Maps
=====================================

This module implements various ML models for disaster risk prediction
with emphasis on fairness across different geographic and demographic groups.
"""

import numpy as np
import pandas as pd
import geopandas as gpd
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from sklearn.model_selection import train_test_split, StratifiedKFold
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import xgboost as xgb
import lightgbm as lgb
from typing import Dict, List, Tuple, Any
import logging
from pathlib import Path
import joblib
import json
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DisasterRiskDataset(Dataset):
    """PyTorch Dataset for disaster risk prediction."""
    
    def __init__(self, features: np.ndarray, labels: np.ndarray, transform=None):
        """
        Initialize dataset.
        
        Args:
            features: Feature array
            labels: Label array
            transform: Optional data transformation
        """
        self.features = torch.FloatTensor(features)
        self.labels = torch.LongTensor(labels)
        self.transform = transform
    
    def __len__(self):
        return len(self.features)
    
    def __getitem__(self, idx):
        feature = self.features[idx]
        label = self.labels[idx]
        
        if self.transform:
            feature = self.transform(feature)
            
        return feature, label


class DisasterRiskMLP(nn.Module):
    """Multi-layer perceptron for disaster risk prediction."""
    
    def __init__(self, input_dim: int, hidden_dims: List[int], num_classes: int, dropout: float = 0.3):
        """
        Initialize MLP model.
        
        Args:
            input_dim: Number of input features
            hidden_dims: List of hidden layer dimensions
            num_classes: Number of output classes
            dropout: Dropout probability
        """
        super(DisasterRiskMLP, self).__init__()
        
        layers = []
        prev_dim = input_dim
        
        # Hidden layers
        for hidden_dim in hidden_dims:
            layers.extend([
                nn.Linear(prev_dim, hidden_dim),
                nn.BatchNorm1d(hidden_dim),
                nn.ReLU(),
                nn.Dropout(dropout)
            ])
            prev_dim = hidden_dim
        
        # Output layer
        layers.append(nn.Linear(prev_dim, num_classes))
        
        self.network = nn.Sequential(*layers)
    
    def forward(self, x):
        return self.network(x)


class GeographicSplitter:
    """Custom data splitter to ensure geographic fairness."""
    
    def __init__(self, gdf: gpd.GeoDataFrame, strategy: str = 'spatial_blocks'):
        """
        Initialize geographic splitter.
        
        Args:
            gdf: GeoDataFrame with spatial information
            strategy: Splitting strategy ('spatial_blocks', 'distance_based', 'administrative')
        """
        self.gdf = gdf
        self.strategy = strategy
    
    def split(self, test_size: float = 0.2, val_size: float = 0.1) -> Tuple[List[int], List[int], List[int]]:
        """
        Split data geographically.
        
        Args:
            test_size: Proportion for test set
            val_size: Proportion for validation set
            
        Returns:
            Tuple of (train_indices, val_indices, test_indices)
        """
        if self.strategy == 'spatial_blocks':
            return self._spatial_block_split(test_size, val_size)
        elif self.strategy == 'distance_based':
            return self._distance_based_split(test_size, val_size)
        else:
            return self._random_split(test_size, val_size)
    
    def _spatial_block_split(self, test_size: float, val_size: float) -> Tuple[List[int], List[int], List[int]]:
        """Split data using spatial blocks."""
        # Get bounding box
        bounds = self.gdf.total_bounds
        
        # Create spatial blocks
        x_blocks = 5
        y_blocks = 4
        
        block_assignments = []
        
        for idx, row in self.gdf.iterrows():
            geom = row.geometry
            centroid = geom.centroid
            
            # Determine block
            x_block = int((centroid.x - bounds[0]) / (bounds[2] - bounds[0]) * x_blocks)
            y_block = int((centroid.y - bounds[1]) / (bounds[3] - bounds[1]) * y_blocks)
            
            block_id = y_block * x_blocks + x_block
            block_assignments.append(block_id)
        
        # Assign blocks to train/val/test
        unique_blocks = list(set(block_assignments))
        n_blocks = len(unique_blocks)
        
        n_test_blocks = max(1, int(n_blocks * test_size))
        n_val_blocks = max(1, int(n_blocks * val_size))
        
        test_blocks = unique_blocks[:n_test_blocks]
        val_blocks = unique_blocks[n_test_blocks:n_test_blocks + n_val_blocks]
        train_blocks = unique_blocks[n_test_blocks + n_val_blocks:]
        
        # Get indices
        train_indices = [i for i, block in enumerate(block_assignments) if block in train_blocks]
        val_indices = [i for i, block in enumerate(block_assignments) if block in val_blocks]
        test_indices = [i for i, block in enumerate(block_assignments) if block in test_blocks]
        
        logger.info(f"Spatial split: {len(train_indices)} train, {len(val_indices)} val, {len(test_indices)} test")
        
        return train_indices, val_indices, test_indices
    
    def _distance_based_split(self, test_size: float, val_size: float) -> Tuple[List[int], List[int], List[int]]:
        """Split data based on geographic distance."""
        # Sample representative points
        n_points = len(self.gdf)
        n_test = int(n_points * test_size)
        n_val = int(n_points * val_size)
        
        # Use random sampling for now (in practice, use distance-based clustering)
        indices = list(range(n_points))
        np.random.shuffle(indices)
        
        test_indices = indices[:n_test]
        val_indices = indices[n_test:n_test + n_val]
        train_indices = indices[n_test + n_val:]
        
        return train_indices, val_indices, test_indices
    
    def _random_split(self, test_size: float, val_size: float) -> Tuple[List[int], List[int], List[int]]:
        """Random split (fallback option)."""
        n_points = len(self.gdf)
        indices = list(range(n_points))
        
        train_val_indices, test_indices = train_test_split(
            indices, test_size=test_size, random_state=42
        )
        
        train_indices, val_indices = train_test_split(
            train_val_indices, test_size=val_size/(1-test_size), random_state=42
        )
        
        return train_indices, val_indices, test_indices


class ModelTrainer:
    """Main class for training disaster risk prediction models."""
    
    def __init__(self, config: Dict):
        """
        Initialize model trainer.
        
        Args:
            config: Training configuration
        """
        self.config = config
        self.models = {}
        self.training_history = {}
        
    def prepare_data(
        self,
        gdf: gpd.GeoDataFrame,
        feature_columns: List[str],
        target_column: str
    ) -> Tuple[np.ndarray, np.ndarray, gpd.GeoDataFrame]:
        """
        Prepare data for training.
        
        Args:
            gdf: GeoDataFrame with features and targets
            feature_columns: List of feature column names
            target_column: Target column name
            
        Returns:
            Tuple of (features, targets, processed_gdf)
        """
        # Remove rows with missing values
        processed_gdf = gdf.dropna(subset=feature_columns + [target_column])
        
        # Extract features and targets
        features = processed_gdf[feature_columns].values
        targets = processed_gdf[target_column].values
        
        # Create risk categories if target is continuous
        if self.config.get('create_risk_categories', True):
            # Convert to risk categories: 0=Low, 1=Medium, 2=High
            targets = self._create_risk_categories(targets)
        
        logger.info(f"Prepared data: {features.shape[0]} samples, {features.shape[1]} features")
        return features, targets, processed_gdf
    
    def _create_risk_categories(self, targets: np.ndarray) -> np.ndarray:
        """Convert continuous targets to risk categories."""
        # Use quantiles to define categories
        low_threshold = np.percentile(targets, 33)
        high_threshold = np.percentile(targets, 67)
        
        risk_categories = np.zeros_like(targets, dtype=int)
        risk_categories[targets > low_threshold] = 1
        risk_categories[targets > high_threshold] = 2
        
        return risk_categories
    
    def train_traditional_models(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: np.ndarray,
        y_val: np.ndarray
    ) -> Dict[str, Any]:
        """
        Train traditional ML models (RF, XGBoost, LightGBM).
        
        Args:
            X_train: Training features
            y_train: Training targets
            X_val: Validation features
            y_val: Validation targets
            
        Returns:
            Dictionary with trained models and metrics
        """
        models = {}
        results = {}
        
        # Random Forest
        logger.info("Training Random Forest...")
        rf_model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            n_jobs=-1
        )
        rf_model.fit(X_train, y_train)
        
        rf_pred = rf_model.predict(X_val)
        rf_metrics = self._calculate_metrics(y_val, rf_pred)
        
        models['random_forest'] = rf_model
        results['random_forest'] = rf_metrics
        
        # XGBoost
        logger.info("Training XGBoost...")
        xgb_model = xgb.XGBClassifier(
            n_estimators=100,
            max_depth=6,
            learning_rate=0.1,
            random_state=42,
            eval_metric='mlogloss'
        )
        xgb_model.fit(
            X_train, y_train,
            eval_set=[(X_val, y_val)],
            verbose=False
        )
        
        xgb_pred = xgb_model.predict(X_val)
        xgb_metrics = self._calculate_metrics(y_val, xgb_pred)
        
        models['xgboost'] = xgb_model
        results['xgboost'] = xgb_metrics
        
        # LightGBM
        logger.info("Training LightGBM...")
        lgb_model = lgb.LGBMClassifier(
            n_estimators=100,
            max_depth=6,
            learning_rate=0.1,
            random_state=42,
            verbose=-1
        )
        lgb_model.fit(
            X_train, y_train,
            eval_set=[(X_val, y_val)],
            callbacks=[lgb.early_stopping(10), lgb.log_evaluation(0)]
        )
        
        lgb_pred = lgb_model.predict(X_val)
        lgb_metrics = self._calculate_metrics(y_val, lgb_pred)
        
        models['lightgbm'] = lgb_model
        results['lightgbm'] = lgb_metrics
        
        self.models.update(models)
        logger.info("Traditional models training completed")
        
        return {'models': models, 'results': results}
    
    def train_neural_network(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: np.ndarray,
        y_val: np.ndarray
    ) -> Dict[str, Any]:
        """
        Train neural network model.
        
        Args:
            X_train: Training features
            y_train: Training targets
            X_val: Validation features
            y_val: Validation targets
            
        Returns:
            Dictionary with trained model and metrics
        """
        logger.info("Training Neural Network...")
        
        # Create datasets
        train_dataset = DisasterRiskDataset(X_train, y_train)
        val_dataset = DisasterRiskDataset(X_val, y_val)
        
        train_loader = DataLoader(
            train_dataset,
            batch_size=self.config.get('batch_size', 64),
            shuffle=True
        )
        val_loader = DataLoader(
            val_dataset,
            batch_size=self.config.get('batch_size', 64),
            shuffle=False
        )
        
        # Initialize model
        model = DisasterRiskMLP(
            input_dim=X_train.shape[1],
            hidden_dims=self.config.get('hidden_dims', [128, 64, 32]),
            num_classes=len(np.unique(y_train)),
            dropout=self.config.get('dropout', 0.3)
        )
        
        # Training setup
        criterion = nn.CrossEntropyLoss()
        optimizer = optim.Adam(
            model.parameters(),
            lr=self.config.get('learning_rate', 0.001)
        )
        
        # Training loop
        num_epochs = self.config.get('num_epochs', 100)
        train_losses = []
        val_losses = []
        val_accuracies = []
        
        for epoch in range(num_epochs):
            # Training
            model.train()
            train_loss = 0.0
            
            for features, labels in train_loader:
                optimizer.zero_grad()
                outputs = model(features)
                loss = criterion(outputs, labels)
                loss.backward()
                optimizer.step()
                train_loss += loss.item()
            
            # Validation
            model.eval()
            val_loss = 0.0
            correct = 0
            total = 0
            
            with torch.no_grad():
                for features, labels in val_loader:
                    outputs = model(features)
                    loss = criterion(outputs, labels)
                    val_loss += loss.item()
                    
                    _, predicted = torch.max(outputs.data, 1)
                    total += labels.size(0)
                    correct += (predicted == labels).sum().item()
            
            # Record metrics
            avg_train_loss = train_loss / len(train_loader)
            avg_val_loss = val_loss / len(val_loader)
            val_accuracy = correct / total
            
            train_losses.append(avg_train_loss)
            val_losses.append(avg_val_loss)
            val_accuracies.append(val_accuracy)
            
            if epoch % 20 == 0:
                logger.info(f"Epoch {epoch}: Train Loss: {avg_train_loss:.4f}, "
                          f"Val Loss: {avg_val_loss:.4f}, Val Acc: {val_accuracy:.4f}")
        
        # Final evaluation
        model.eval()
        y_pred = []
        with torch.no_grad():
            for features, _ in val_loader:
                outputs = model(features)
                _, predicted = torch.max(outputs.data, 1)
                y_pred.extend(predicted.numpy())
        
        nn_metrics = self._calculate_metrics(y_val, np.array(y_pred))
        
        self.models['neural_network'] = model
        self.training_history['neural_network'] = {
            'train_losses': train_losses,
            'val_losses': val_losses,
            'val_accuracies': val_accuracies
        }
        
        logger.info("Neural network training completed")
        
        return {
            'model': model,
            'metrics': nn_metrics,
            'history': self.training_history['neural_network']
        }
    
    def _calculate_metrics(self, y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
        """Calculate evaluation metrics."""
        return {
            'accuracy': accuracy_score(y_true, y_pred),
            'precision': precision_score(y_true, y_pred, average='weighted'),
            'recall': recall_score(y_true, y_pred, average='weighted'),
            'f1_score': f1_score(y_true, y_pred, average='weighted')
        }
    
    def cross_validate_models(
        self,
        features: np.ndarray,
        targets: np.ndarray,
        gdf: gpd.GeoDataFrame,
        cv_folds: int = 5
    ) -> Dict[str, Dict[str, List[float]]]:
        """
        Perform geographic cross-validation.
        
        Args:
            features: Feature array
            targets: Target array
            gdf: GeoDataFrame for geographic splitting
            cv_folds: Number of CV folds
            
        Returns:
            Cross-validation results
        """
        logger.info(f"Performing {cv_folds}-fold geographic cross-validation...")
        
        splitter = GeographicSplitter(gdf, strategy='spatial_blocks')
        cv_results = {}
        
        for model_name in ['random_forest', 'xgboost', 'lightgbm']:
            cv_results[model_name] = {
                'accuracy': [],
                'precision': [],
                'recall': [],
                'f1_score': []
            }
        
        for fold in range(cv_folds):
            logger.info(f"Processing fold {fold + 1}/{cv_folds}")
            
            # Split data geographically
            train_idx, val_idx, _ = splitter.split(test_size=0.2, val_size=0.2)
            
            X_train, X_val = features[train_idx], features[val_idx]
            y_train, y_val = targets[train_idx], targets[val_idx]
            
            # Train and evaluate each model
            traditional_results = self.train_traditional_models(X_train, y_train, X_val, y_val)
            
            for model_name, metrics in traditional_results['results'].items():
                for metric_name, value in metrics.items():
                    cv_results[model_name][metric_name].append(value)
        
        # Calculate mean and std for each metric
        for model_name in cv_results:
            for metric_name in cv_results[model_name]:
                values = cv_results[model_name][metric_name]
                cv_results[model_name][metric_name] = {
                    'mean': np.mean(values),
                    'std': np.std(values),
                    'values': values
                }
        
        logger.info("Cross-validation completed")
        return cv_results
    
    def save_models(self, output_dir: str) -> Dict[str, str]:
        """
        Save trained models to disk.
        
        Args:
            output_dir: Output directory
            
        Returns:
            Dictionary with saved model paths
        """
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        saved_paths = {}
        
        for model_name, model in self.models.items():
            if model_name == 'neural_network':
                # Save PyTorch model
                model_path = f"{output_dir}/{model_name}.pth"
                torch.save(model.state_dict(), model_path)
            else:
                # Save sklearn/xgboost/lightgbm models
                model_path = f"{output_dir}/{model_name}.joblib"
                joblib.dump(model, model_path)
            
            saved_paths[model_name] = model_path
            logger.info(f"Saved {model_name} to {model_path}")
        
        # Save training history
        if self.training_history:
            history_path = f"{output_dir}/training_history.json"
            with open(history_path, 'w') as f:
                json.dump(self.training_history, f, indent=2)
            saved_paths['training_history'] = history_path
        
        return saved_paths


class ModelEnsemble:
    """Ensemble of multiple models for improved predictions."""
    
    def __init__(self, models: Dict[str, Any], weights: Dict[str, float] = None):
        """
        Initialize model ensemble.
        
        Args:
            models: Dictionary of trained models
            weights: Optional weights for each model
        """
        self.models = models
        self.weights = weights or {name: 1.0 for name in models.keys()}
        
        # Normalize weights
        total_weight = sum(self.weights.values())
        self.weights = {name: w/total_weight for name, w in self.weights.items()}
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        Make ensemble predictions.
        
        Args:
            X: Input features
            
        Returns:
            Ensemble predictions
        """
        predictions = []
        
        for model_name, model in self.models.items():
            if model_name == 'neural_network':
                # PyTorch model prediction
                model.eval()
                with torch.no_grad():
                    X_tensor = torch.FloatTensor(X)
                    outputs = model(X_tensor)
                    _, pred = torch.max(outputs, 1)
                    pred = pred.numpy()
            else:
                # Sklearn-like model prediction
                pred = model.predict(X)
            
            predictions.append(pred * self.weights[model_name])
        
        # Weighted average (for classification, could use voting)
        ensemble_pred = np.sum(predictions, axis=0)
        return np.round(ensemble_pred).astype(int)
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """
        Make ensemble probability predictions.
        
        Args:
            X: Input features
            
        Returns:
            Ensemble probabilities
        """
        probabilities = []
        
        for model_name, model in self.models.items():
            if model_name == 'neural_network':
                # PyTorch model probabilities
                model.eval()
                with torch.no_grad():
                    X_tensor = torch.FloatTensor(X)
                    outputs = model(X_tensor)
                    probs = torch.softmax(outputs, dim=1).numpy()
            else:
                # Sklearn-like model probabilities
                probs = model.predict_proba(X)
            
            probabilities.append(probs * self.weights[model_name])
        
        # Weighted average of probabilities
        ensemble_probs = np.sum(probabilities, axis=0)
        return ensemble_probs


def main():
    """Example usage of the ML training pipeline."""
    # Configuration
    config = {
        'batch_size': 64,
        'hidden_dims': [128, 64, 32],
        'dropout': 0.3,
        'learning_rate': 0.001,
        'num_epochs': 100,
        'create_risk_categories': True
    }
    
    # Example: Load processed data
    data_path = './data/processed/florida_2023/engineered_features.geojson'
    
    try:
        # Read processed data
        gdf = gpd.read_file(data_path)
        
        # Define features and target
        feature_columns = [col for col in gdf.columns 
                          if col not in ['grid_id', 'geometry', 'risk_level']]
        target_column = 'risk_level'  # Assuming this exists
        
        # Initialize trainer
        trainer = ModelTrainer(config)
        
        # Prepare data
        features, targets, processed_gdf = trainer.prepare_data(
            gdf, feature_columns, target_column
        )
        
        # Geographic data split
        splitter = GeographicSplitter(processed_gdf)
        train_idx, val_idx, test_idx = splitter.split()
        
        X_train, X_val, X_test = features[train_idx], features[val_idx], features[test_idx]
        y_train, y_val, y_test = targets[train_idx], targets[val_idx], targets[test_idx]
        
        # Train models
        traditional_results = trainer.train_traditional_models(X_train, y_train, X_val, y_val)
        nn_results = trainer.train_neural_network(X_train, y_train, X_val, y_val)
        
        # Cross-validation
        cv_results = trainer.cross_validate_models(features, targets, processed_gdf)
        
        # Save models
        model_paths = trainer.save_models('./models/saved')
        
        # Create ensemble
        ensemble = ModelEnsemble(trainer.models)
        ensemble_pred = ensemble.predict(X_test)
        ensemble_metrics = trainer._calculate_metrics(y_test, ensemble_pred)
        
        print("Training completed successfully!")
        print(f"Best individual model: {max(traditional_results['results'], key=lambda x: traditional_results['results'][x]['f1_score'])}")
        print(f"Ensemble F1 Score: {ensemble_metrics['f1_score']:.4f}")
        
    except Exception as e:
        print(f"Training failed: {e}")


if __name__ == "__main__":
    main()
