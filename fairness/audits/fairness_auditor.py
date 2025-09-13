"""
Fairness Auditing Module for Fair Maps
======================================

This module implements comprehensive fairness auditing for disaster response models,
ensuring equitable performance across different geographic and demographic groups.
"""

import numpy as np
import pandas as pd
import geopandas as gpd
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.metrics import confusion_matrix, classification_report
from scipy import stats
from typing import Dict, List, Tuple, Any, Optional
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
import logging
from pathlib import Path
import json

# Try to import fairness libraries
try:
    from aif360.datasets import BinaryLabelDataset
    from aif360.metrics import BinaryLabelDatasetMetric, ClassificationMetric
    from aif360.algorithms.preprocessing import Reweighing
    from aif360.algorithms.postprocessing import EqOddsPostprocessing
    AIF360_AVAILABLE = True
except ImportError:
    AIF360_AVAILABLE = False
    warnings.warn("AIF360 not available. Some fairness metrics will be limited.")

try:
    from fairlearn.metrics import demographic_parity_difference, equalized_odds_difference
    from fairlearn.metrics import MetricFrame
    from fairlearn.postprocessing import ThresholdOptimizer
    FAIRLEARN_AVAILABLE = True
except ImportError:
    FAIRLEARN_AVAILABLE = False
    warnings.warn("Fairlearn not available. Some fairness metrics will be limited.")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GeographicFairnessAuditor:
    """Audit fairness across different geographic regions."""
    
    def __init__(self, gdf: gpd.GeoDataFrame):
        """
        Initialize geographic fairness auditor.
        
        Args:
            gdf: GeoDataFrame with spatial information and model predictions
        """
        self.gdf = gdf
        self.regions = self._create_geographic_regions()
        
    def _create_geographic_regions(self) -> Dict[str, List[int]]:
        """Create geographic regions for fairness analysis."""
        bounds = self.gdf.total_bounds
        
        # Create quadrants
        mid_x = (bounds[0] + bounds[2]) / 2
        mid_y = (bounds[1] + bounds[3]) / 2
        
        regions = {}
        
        for idx, row in self.gdf.iterrows():
            geom = row.geometry
            centroid = geom.centroid
            
            if centroid.x < mid_x and centroid.y < mid_y:
                region = 'southwest'
            elif centroid.x >= mid_x and centroid.y < mid_y:
                region = 'southeast'
            elif centroid.x < mid_x and centroid.y >= mid_y:
                region = 'northwest'
            else:
                region = 'northeast'
            
            if region not in regions:
                regions[region] = []
            regions[region].append(idx)
        
        logger.info(f"Created {len(regions)} geographic regions")
        return regions
    
    def audit_geographic_fairness(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        y_proba: Optional[np.ndarray] = None
    ) -> Dict[str, Any]:
        """
        Audit fairness across geographic regions.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            y_proba: Prediction probabilities (optional)
            
        Returns:
            Dictionary with fairness metrics by region
        """
        results = {}
        
        # Calculate metrics for each region
        for region_name, indices in self.regions.items():
            if len(indices) == 0:
                continue
                
            region_y_true = y_true[indices]
            region_y_pred = y_pred[indices]
            
            # Basic metrics
            metrics = {
                'accuracy': accuracy_score(region_y_true, region_y_pred),
                'precision': precision_score(region_y_true, region_y_pred, average='weighted'),
                'recall': recall_score(region_y_true, region_y_pred, average='weighted'),
                'f1_score': f1_score(region_y_true, region_y_pred, average='weighted'),
                'sample_count': len(indices)
            }
            
            # Confusion matrix
            cm = confusion_matrix(region_y_true, region_y_pred)
            metrics['confusion_matrix'] = cm.tolist()
            
            # Class distribution
            unique, counts = np.unique(region_y_true, return_counts=True)
            metrics['class_distribution'] = dict(zip(unique.tolist(), counts.tolist()))
            
            results[region_name] = metrics
        
        # Calculate fairness disparities
        disparities = self._calculate_geographic_disparities(results)
        
        return {
            'regional_metrics': results,
            'disparities': disparities,
            'fairness_summary': self._summarize_geographic_fairness(results, disparities)
        }
    
    def _calculate_geographic_disparities(self, regional_results: Dict) -> Dict[str, float]:
        """Calculate disparities between regions."""
        metrics = ['accuracy', 'precision', 'recall', 'f1_score']
        disparities = {}
        
        for metric in metrics:
            values = [regional_results[region][metric] for region in regional_results]
            if len(values) > 1:
                disparities[f'{metric}_max_diff'] = max(values) - min(values)
                disparities[f'{metric}_std'] = np.std(values)
                disparities[f'{metric}_cv'] = np.std(values) / np.mean(values) if np.mean(values) > 0 else 0
        
        return disparities
    
    def _summarize_geographic_fairness(
        self,
        regional_results: Dict,
        disparities: Dict
    ) -> Dict[str, Any]:
        """Create summary of geographic fairness."""
        # Define fairness thresholds
        fairness_thresholds = {
            'accuracy_max_diff': 0.05,  # 5% max difference
            'f1_score_max_diff': 0.05,
            'accuracy_cv': 0.1,  # 10% coefficient of variation
            'f1_score_cv': 0.1
        }
        
        # Check fairness
        fairness_issues = {}
        for metric, threshold in fairness_thresholds.items():
            if metric in disparities:
                fairness_issues[metric] = disparities[metric] > threshold
        
        # Overall fairness score (1 = fair, 0 = unfair)
        fairness_violations = sum(fairness_issues.values())
        fairness_score = 1 - (fairness_violations / len(fairness_issues))
        
        return {
            'fairness_score': fairness_score,
            'fairness_issues': fairness_issues,
            'worst_performing_region': min(regional_results.keys(), 
                                         key=lambda x: regional_results[x]['f1_score']),
            'best_performing_region': max(regional_results.keys(), 
                                        key=lambda x: regional_results[x]['f1_score']),
            'recommendation': self._get_fairness_recommendation(fairness_score)
        }
    
    def _get_fairness_recommendation(self, fairness_score: float) -> str:
        """Get recommendation based on fairness score."""
        if fairness_score >= 0.9:
            return "Model shows good geographic fairness. Continue monitoring."
        elif fairness_score >= 0.7:
            return "Minor geographic disparities detected. Consider rebalancing training data."
        elif fairness_score >= 0.5:
            return "Significant geographic fairness issues. Implement bias correction techniques."
        else:
            return "Severe geographic bias detected. Model requires major fairness interventions."


class DemographicFairnessAuditor:
    """Audit fairness across demographic groups."""
    
    def __init__(self, demographic_data: pd.DataFrame):
        """
        Initialize demographic fairness auditor.
        
        Args:
            demographic_data: DataFrame with demographic information
        """
        self.demographic_data = demographic_data
        
    def audit_demographic_fairness(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        y_proba: Optional[np.ndarray] = None,
        sensitive_features: List[str] = None
    ) -> Dict[str, Any]:
        """
        Audit fairness across demographic groups.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            y_proba: Prediction probabilities
            sensitive_features: List of sensitive feature columns
            
        Returns:
            Dictionary with demographic fairness metrics
        """
        if sensitive_features is None:
            sensitive_features = ['population_density_category', 'urban_rural_status']
        
        results = {}
        
        for feature in sensitive_features:
            if feature not in self.demographic_data.columns:
                continue
                
            feature_results = self._audit_single_feature(
                y_true, y_pred, y_proba, feature
            )
            results[feature] = feature_results
        
        # Calculate overall demographic fairness
        overall_fairness = self._calculate_overall_demographic_fairness(results)
        
        return {
            'feature_results': results,
            'overall_fairness': overall_fairness
        }
    
    def _audit_single_feature(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        y_proba: Optional[np.ndarray],
        feature: str
    ) -> Dict[str, Any]:
        """Audit fairness for a single demographic feature."""
        feature_values = self.demographic_data[feature].values
        unique_groups = np.unique(feature_values)
        
        group_metrics = {}
        
        for group in unique_groups:
            if pd.isna(group):
                continue
                
            group_mask = feature_values == group
            group_y_true = y_true[group_mask]
            group_y_pred = y_pred[group_mask]
            
            if len(group_y_true) == 0:
                continue
                
            metrics = {
                'accuracy': accuracy_score(group_y_true, group_y_pred),
                'precision': precision_score(group_y_true, group_y_pred, average='weighted'),
                'recall': recall_score(group_y_true, group_y_pred, average='weighted'),
                'f1_score': f1_score(group_y_true, group_y_pred, average='weighted'),
                'sample_count': len(group_y_true),
                'positive_rate': np.mean(group_y_pred > 0)  # For risk prediction
            }
            
            group_metrics[str(group)] = metrics
        
        # Calculate fairness metrics
        fairness_metrics = self._calculate_fairness_metrics(
            y_true, y_pred, feature_values
        )
        
        return {
            'group_metrics': group_metrics,
            'fairness_metrics': fairness_metrics
        }
    
    def _calculate_fairness_metrics(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        sensitive_feature: np.ndarray
    ) -> Dict[str, float]:
        """Calculate standard fairness metrics."""
        fairness_metrics = {}
        
        # Statistical parity (demographic parity)
        groups = np.unique(sensitive_feature)
        if len(groups) >= 2:
            positive_rates = []
            for group in groups:
                if not pd.isna(group):
                    group_mask = sensitive_feature == group
                    if np.sum(group_mask) > 0:
                        positive_rate = np.mean(y_pred[group_mask] > 0)
                        positive_rates.append(positive_rate)
            
            if len(positive_rates) >= 2:
                fairness_metrics['demographic_parity_diff'] = max(positive_rates) - min(positive_rates)
        
        # Equalized odds (if libraries available)
        if FAIRLEARN_AVAILABLE:
            try:
                fairness_metrics['equalized_odds_diff'] = equalized_odds_difference(
                    y_true, y_pred, sensitive_features=sensitive_feature
                )
            except Exception as e:
                logger.warning(f"Could not calculate equalized odds: {e}")
        
        return fairness_metrics
    
    def _calculate_overall_demographic_fairness(self, results: Dict) -> Dict[str, Any]:
        """Calculate overall demographic fairness score."""
        total_violations = 0
        total_checks = 0
        
        for feature, feature_results in results.items():
            fairness_metrics = feature_results.get('fairness_metrics', {})
            
            # Check demographic parity
            if 'demographic_parity_diff' in fairness_metrics:
                total_checks += 1
                if fairness_metrics['demographic_parity_diff'] > 0.1:  # 10% threshold
                    total_violations += 1
            
            # Check equalized odds
            if 'equalized_odds_diff' in fairness_metrics:
                total_checks += 1
                if fairness_metrics['equalized_odds_diff'] > 0.1:  # 10% threshold
                    total_violations += 1
        
        fairness_score = 1 - (total_violations / total_checks) if total_checks > 0 else 1
        
        return {
            'fairness_score': fairness_score,
            'violations': total_violations,
            'total_checks': total_checks,
            'recommendation': self._get_demographic_recommendation(fairness_score)
        }
    
    def _get_demographic_recommendation(self, fairness_score: float) -> str:
        """Get recommendation for demographic fairness."""
        if fairness_score >= 0.9:
            return "Model shows good demographic fairness."
        elif fairness_score >= 0.7:
            return "Minor demographic disparities. Consider data rebalancing."
        elif fairness_score >= 0.5:
            return "Significant demographic bias. Implement fairness interventions."
        else:
            return "Severe demographic bias. Major model revision needed."


class FairnessMitigator:
    """Implement fairness mitigation techniques."""
    
    def __init__(self):
        self.mitigation_strategies = {}
        
    def apply_threshold_optimization(
        self,
        y_true: np.ndarray,
        y_proba: np.ndarray,
        sensitive_features: np.ndarray,
        constraint: str = 'demographic_parity'
    ) -> Tuple[np.ndarray, Dict[str, float]]:
        """
        Apply threshold optimization for fairness.
        
        Args:
            y_true: True labels
            y_proba: Prediction probabilities
            sensitive_features: Sensitive feature values
            constraint: Fairness constraint ('demographic_parity' or 'equalized_odds')
            
        Returns:
            Tuple of (adjusted_predictions, fairness_metrics)
        """
        if not FAIRLEARN_AVAILABLE:
            logger.warning("Fairlearn not available. Using simple threshold adjustment.")
            return self._simple_threshold_adjustment(y_true, y_proba, sensitive_features)
        
        try:
            # Use Fairlearn's ThresholdOptimizer
            threshold_optimizer = ThresholdOptimizer(
                estimator=None,  # We'll use probabilities directly
                constraints=constraint,
                predict_method='predict_proba'
            )
            
            # Create a simple probability-based classifier
            class ProbabilityClassifier:
                def __init__(self, probabilities):
                    self.probabilities = probabilities
                
                def predict_proba(self, X):
                    # Return probabilities for binary classification
                    probs = np.column_stack([1 - self.probabilities, self.probabilities])
                    return probs
            
            prob_classifier = ProbabilityClassifier(y_proba)
            
            # Fit threshold optimizer
            threshold_optimizer.fit(None, y_true, sensitive_features=sensitive_features)
            
            # Apply optimized thresholds
            adjusted_pred = threshold_optimizer.predict(
                None, sensitive_features=sensitive_features
            )
            
            # Calculate fairness metrics
            fairness_metrics = {
                'demographic_parity_diff': demographic_parity_difference(
                    y_true, adjusted_pred, sensitive_features=sensitive_features
                ),
                'equalized_odds_diff': equalized_odds_difference(
                    y_true, adjusted_pred, sensitive_features=sensitive_features
                )
            }
            
            return adjusted_pred, fairness_metrics
            
        except Exception as e:
            logger.warning(f"Fairlearn optimization failed: {e}. Using simple adjustment.")
            return self._simple_threshold_adjustment(y_true, y_proba, sensitive_features)
    
    def _simple_threshold_adjustment(
        self,
        y_true: np.ndarray,
        y_proba: np.ndarray,
        sensitive_features: np.ndarray
    ) -> Tuple[np.ndarray, Dict[str, float]]:
        """Simple threshold adjustment for fairness."""
        unique_groups = np.unique(sensitive_features)
        adjusted_pred = np.zeros_like(y_true)
        
        # Calculate group-specific thresholds
        thresholds = {}
        
        for group in unique_groups:
            if pd.isna(group):
                continue
                
            group_mask = sensitive_features == group
            group_y_true = y_true[group_mask]
            group_y_proba = y_proba[group_mask]
            
            if len(group_y_true) == 0:
                continue
            
            # Find threshold that maximizes F1 score for this group
            best_threshold = 0.5
            best_f1 = 0
            
            for threshold in np.arange(0.1, 0.9, 0.05):
                group_pred = (group_y_proba > threshold).astype(int)
                if len(np.unique(group_pred)) > 1:  # Avoid all same predictions
                    f1 = f1_score(group_y_true, group_pred, average='weighted')
                    if f1 > best_f1:
                        best_f1 = f1
                        best_threshold = threshold
            
            thresholds[group] = best_threshold
            adjusted_pred[group_mask] = (group_y_proba > best_threshold).astype(int)
        
        # Calculate simple fairness metrics
        positive_rates = []
        for group in unique_groups:
            if not pd.isna(group):
                group_mask = sensitive_features == group
                if np.sum(group_mask) > 0:
                    positive_rate = np.mean(adjusted_pred[group_mask])
                    positive_rates.append(positive_rate)
        
        fairness_metrics = {
            'demographic_parity_diff': max(positive_rates) - min(positive_rates) if len(positive_rates) > 1 else 0,
            'group_thresholds': thresholds
        }
        
        return adjusted_pred, fairness_metrics
    
    def apply_data_reweighting(
        self,
        X: np.ndarray,
        y: np.ndarray,
        sensitive_features: np.ndarray
    ) -> np.ndarray:
        """
        Apply data reweighting for fairness during training.
        
        Args:
            X: Feature matrix
            y: Target labels
            sensitive_features: Sensitive feature values
            
        Returns:
            Sample weights for fair training
        """
        if not AIF360_AVAILABLE:
            logger.warning("AIF360 not available. Using simple reweighting.")
            return self._simple_reweighting(y, sensitive_features)
        
        try:
            # Create AIF360 dataset
            df = pd.DataFrame(X)
            df['y'] = y
            df['sensitive'] = sensitive_features
            
            dataset = BinaryLabelDataset(
                df=df,
                label_names=['y'],
                protected_attribute_names=['sensitive']
            )
            
            # Apply reweighting
            reweighting = Reweighing(
                unprivileged_groups=[{'sensitive': 0}],
                privileged_groups=[{'sensitive': 1}]
            )
            
            reweighted_dataset = reweighting.fit_transform(dataset)
            
            return reweighted_dataset.instance_weights
            
        except Exception as e:
            logger.warning(f"AIF360 reweighting failed: {e}. Using simple reweighting.")
            return self._simple_reweighting(y, sensitive_features)
    
    def _simple_reweighting(
        self,
        y: np.ndarray,
        sensitive_features: np.ndarray
    ) -> np.ndarray:
        """Simple reweighting based on group representation."""
        weights = np.ones_like(y, dtype=float)
        
        # Calculate group sizes
        unique_groups = np.unique(sensitive_features)
        group_sizes = {}
        
        for group in unique_groups:
            if not pd.isna(group):
                group_mask = sensitive_features == group
                group_sizes[group] = np.sum(group_mask)
        
        # Reweight to balance groups
        max_size = max(group_sizes.values()) if group_sizes else 1
        
        for group, size in group_sizes.items():
            if not pd.isna(group):
                group_mask = sensitive_features == group
                weight = max_size / size if size > 0 else 1
                weights[group_mask] = weight
        
        return weights


class FairnessReporter:
    """Generate comprehensive fairness reports."""
    
    def __init__(self, output_dir: str):
        """
        Initialize fairness reporter.
        
        Args:
            output_dir: Directory for saving reports
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_comprehensive_report(
        self,
        geo_audit_results: Dict,
        demo_audit_results: Dict,
        model_metrics: Dict,
        dataset_info: Dict
    ) -> str:
        """
        Generate comprehensive fairness audit report.
        
        Args:
            geo_audit_results: Geographic fairness audit results
            demo_audit_results: Demographic fairness audit results
            model_metrics: Overall model performance metrics
            dataset_info: Information about the dataset
            
        Returns:
            Path to generated report
        """
        report = {
            'metadata': {
                'generated_at': pd.Timestamp.now().isoformat(),
                'model_type': dataset_info.get('model_type', 'Unknown'),
                'dataset_size': dataset_info.get('dataset_size', 'Unknown'),
                'geographic_scope': dataset_info.get('geographic_scope', 'Unknown')
            },
            'executive_summary': self._create_executive_summary(
                geo_audit_results, demo_audit_results, model_metrics
            ),
            'geographic_fairness': geo_audit_results,
            'demographic_fairness': demo_audit_results,
            'model_performance': model_metrics,
            'recommendations': self._create_recommendations(
                geo_audit_results, demo_audit_results
            )
        }
        
        # Save JSON report
        report_path = self.output_dir / 'fairness_audit_report.json'
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        # Generate visualizations
        self._create_visualizations(geo_audit_results, demo_audit_results)
        
        # Generate HTML report
        html_path = self._create_html_report(report)
        
        logger.info(f"Fairness report generated: {html_path}")
        return str(html_path)
    
    def _create_executive_summary(
        self,
        geo_results: Dict,
        demo_results: Dict,
        model_metrics: Dict
    ) -> Dict[str, Any]:
        """Create executive summary of fairness audit."""
        geo_fairness = geo_results.get('fairness_summary', {}).get('fairness_score', 0)
        demo_fairness = demo_results.get('overall_fairness', {}).get('fairness_score', 0)
        
        overall_fairness = (geo_fairness + demo_fairness) / 2
        
        return {
            'overall_fairness_score': overall_fairness,
            'geographic_fairness_score': geo_fairness,
            'demographic_fairness_score': demo_fairness,
            'model_accuracy': model_metrics.get('accuracy', 'Unknown'),
            'primary_concerns': self._identify_primary_concerns(geo_results, demo_results),
            'fairness_level': self._classify_fairness_level(overall_fairness)
        }
    
    def _identify_primary_concerns(self, geo_results: Dict, demo_results: Dict) -> List[str]:
        """Identify primary fairness concerns."""
        concerns = []
        
        # Geographic concerns
        geo_issues = geo_results.get('fairness_summary', {}).get('fairness_issues', {})
        if any(geo_issues.values()):
            concerns.append("Geographic performance disparities detected")
        
        # Demographic concerns
        demo_fairness = demo_results.get('overall_fairness', {})
        if demo_fairness.get('violations', 0) > 0:
            concerns.append("Demographic bias detected")
        
        if not concerns:
            concerns.append("No major fairness issues detected")
        
        return concerns
    
    def _classify_fairness_level(self, fairness_score: float) -> str:
        """Classify overall fairness level."""
        if fairness_score >= 0.9:
            return "Excellent"
        elif fairness_score >= 0.8:
            return "Good"
        elif fairness_score >= 0.7:
            return "Acceptable"
        elif fairness_score >= 0.5:
            return "Poor"
        else:
            return "Critical"
    
    def _create_recommendations(
        self,
        geo_results: Dict,
        demo_results: Dict
    ) -> List[str]:
        """Create actionable recommendations."""
        recommendations = []
        
        # Geographic recommendations
        geo_score = geo_results.get('fairness_summary', {}).get('fairness_score', 1)
        if geo_score < 0.8:
            recommendations.extend([
                "Collect additional training data from underperforming regions",
                "Implement region-specific model fine-tuning",
                "Consider ensemble approaches with regional specialization"
            ])
        
        # Demographic recommendations
        demo_score = demo_results.get('overall_fairness', {}).get('fairness_score', 1)
        if demo_score < 0.8:
            recommendations.extend([
                "Apply demographic reweighting during model training",
                "Use threshold optimization for fair predictions",
                "Augment training data for underrepresented groups"
            ])
        
        if not recommendations:
            recommendations.append("Continue monitoring fairness metrics over time")
        
        return recommendations
    
    def _create_visualizations(self, geo_results: Dict, demo_results: Dict):
        """Create fairness visualization plots."""
        # Geographic fairness plot
        if 'regional_metrics' in geo_results:
            self._plot_geographic_fairness(geo_results['regional_metrics'])
        
        # Demographic fairness plot
        if 'feature_results' in demo_results:
            self._plot_demographic_fairness(demo_results['feature_results'])
    
    def _plot_geographic_fairness(self, regional_metrics: Dict):
        """Plot geographic fairness metrics."""
        regions = list(regional_metrics.keys())
        metrics = ['accuracy', 'precision', 'recall', 'f1_score']
        
        fig, axes = plt.subplots(2, 2, figsize=(12, 10))
        axes = axes.flatten()
        
        for i, metric in enumerate(metrics):
            values = [regional_metrics[region][metric] for region in regions]
            axes[i].bar(regions, values)
            axes[i].set_title(f'{metric.capitalize()} by Region')
            axes[i].set_ylabel(metric.capitalize())
            axes[i].tick_params(axis='x', rotation=45)
        
        plt.tight_layout()
        plt.savefig(self.output_dir / 'geographic_fairness.png', dpi=300, bbox_inches='tight')
        plt.close()
    
    def _plot_demographic_fairness(self, feature_results: Dict):
        """Plot demographic fairness metrics."""
        for feature_name, results in feature_results.items():
            if 'group_metrics' not in results:
                continue
                
            group_metrics = results['group_metrics']
            groups = list(group_metrics.keys())
            
            if len(groups) < 2:
                continue
            
            metrics = ['accuracy', 'f1_score', 'positive_rate']
            
            fig, axes = plt.subplots(1, 3, figsize=(15, 5))
            
            for i, metric in enumerate(metrics):
                values = [group_metrics[group][metric] for group in groups if metric in group_metrics[group]]
                if values:
                    axes[i].bar(groups[:len(values)], values)
                    axes[i].set_title(f'{metric.replace("_", " ").title()} by {feature_name}')
                    axes[i].set_ylabel(metric.replace("_", " ").title())
                    axes[i].tick_params(axis='x', rotation=45)
            
            plt.tight_layout()
            plt.savefig(
                self.output_dir / f'demographic_fairness_{feature_name}.png',
                dpi=300, bbox_inches='tight'
            )
            plt.close()
    
    def _create_html_report(self, report_data: Dict) -> Path:
        """Create HTML fairness report."""
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Fairness Audit Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                .header {{ background-color: #f0f0f0; padding: 20px; border-radius: 5px; }}
                .section {{ margin: 20px 0; }}
                .metric {{ background-color: #f9f9f9; padding: 10px; margin: 5px 0; border-radius: 3px; }}
                .score {{ font-size: 24px; font-weight: bold; }}
                .recommendations {{ background-color: #fff3cd; padding: 15px; border-radius: 5px; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>Fair Maps - Fairness Audit Report</h1>
                <p>Generated: {report_data['metadata']['generated_at']}</p>
            </div>
            
            <div class="section">
                <h2>Executive Summary</h2>
                <div class="metric">
                    <strong>Overall Fairness Score:</strong> 
                    <span class="score">{report_data['executive_summary']['overall_fairness_score']:.2f}</span>
                    ({report_data['executive_summary']['fairness_level']})
                </div>
                <div class="metric">
                    <strong>Geographic Fairness:</strong> {report_data['executive_summary']['geographic_fairness_score']:.2f}
                </div>
                <div class="metric">
                    <strong>Demographic Fairness:</strong> {report_data['executive_summary']['demographic_fairness_score']:.2f}
                </div>
            </div>
            
            <div class="section">
                <h2>Primary Concerns</h2>
                <ul>
                    {''.join([f'<li>{concern}</li>' for concern in report_data['executive_summary']['primary_concerns']])}
                </ul>
            </div>
            
            <div class="section recommendations">
                <h2>Recommendations</h2>
                <ol>
                    {''.join([f'<li>{rec}</li>' for rec in report_data['recommendations']])}
                </ol>
            </div>
        </body>
        </html>
        """
        
        html_path = self.output_dir / 'fairness_report.html'
        with open(html_path, 'w') as f:
            f.write(html_content)
        
        return html_path


def main():
    """Example usage of fairness auditing system."""
    # Example data
    np.random.seed(42)
    n_samples = 1000
    
    # Create synthetic spatial data
    x_coords = np.random.uniform(-80, -79, n_samples)
    y_coords = np.random.uniform(25, 26, n_samples)
    
    from shapely.geometry import Point
    geometry = [Point(x, y) for x, y in zip(x_coords, y_coords)]
    
    # Create synthetic predictions and labels
    y_true = np.random.randint(0, 3, n_samples)  # 3 risk levels
    y_pred = np.random.randint(0, 3, n_samples)
    y_proba = np.random.random(n_samples)
    
    # Create GeoDataFrame
    gdf = gpd.GeoDataFrame({
        'geometry': geometry,
        'true_risk': y_true,
        'predicted_risk': y_pred,
        'risk_probability': y_proba
    })
    
    # Create demographic data
    demographic_data = pd.DataFrame({
        'population_density_category': np.random.choice(['low', 'medium', 'high'], n_samples),
        'urban_rural_status': np.random.choice(['urban', 'rural'], n_samples)
    })
    
    try:
        # Geographic fairness audit
        geo_auditor = GeographicFairnessAuditor(gdf)
        geo_results = geo_auditor.audit_geographic_fairness(y_true, y_pred, y_proba)
        
        # Demographic fairness audit
        demo_auditor = DemographicFairnessAuditor(demographic_data)
        demo_results = demo_auditor.audit_demographic_fairness(
            y_true, y_pred, y_proba,
            sensitive_features=['population_density_category', 'urban_rural_status']
        )
        
        # Generate report
        reporter = FairnessReporter('./fairness/reports')
        
        model_metrics = {
            'accuracy': accuracy_score(y_true, y_pred),
            'f1_score': f1_score(y_true, y_pred, average='weighted')
        }
        
        dataset_info = {
            'model_type': 'Disaster Risk Prediction',
            'dataset_size': n_samples,
            'geographic_scope': 'Florida (synthetic)'
        }
        
        report_path = reporter.generate_comprehensive_report(
            geo_results, demo_results, model_metrics, dataset_info
        )
        
        print("Fairness audit completed successfully!")
        print(f"Report saved to: {report_path}")
        print(f"Geographic fairness score: {geo_results['fairness_summary']['fairness_score']:.2f}")
        print(f"Demographic fairness score: {demo_results['overall_fairness']['fairness_score']:.2f}")
        
    except Exception as e:
        print(f"Fairness audit failed: {e}")


if __name__ == "__main__":
    main()
