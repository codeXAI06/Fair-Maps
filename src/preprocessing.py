"""
Data Preprocessing Module for Fair Maps
=======================================

This module handles data cleaning, standardization, and preparation for ML models.
Ensures data quality and consistency across different sources.
"""

import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_bounds
import warnings
from typing import Dict, List, Optional, Tuple, Union
from pathlib import Path
import logging
from datetime import datetime
from shapely.geometry import Point, Polygon
from sklearn.preprocessing import StandardScaler, RobustScaler

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

warnings.filterwarnings('ignore', category=UserWarning)


class GeospatialProcessor:
    """Handle geospatial data preprocessing and standardization."""
    
    def __init__(self, target_crs: str = 'EPSG:4326'):
        """
        Initialize processor with target coordinate reference system.
        
        Args:
            target_crs: Target CRS for all spatial data (default: WGS84)
        """
        self.target_crs = target_crs
        
    def standardize_crs(self, gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
        """
        Standardize coordinate reference system for a GeoDataFrame.
        
        Args:
            gdf: Input GeoDataFrame
            
        Returns:
            GeoDataFrame with standardized CRS
        """
        if gdf.crs is None:
            logger.warning("No CRS found, assuming WGS84")
            gdf = gdf.set_crs(self.target_crs)
        elif gdf.crs != self.target_crs:
            logger.info(f"Reprojecting from {gdf.crs} to {self.target_crs}")
            gdf = gdf.to_crs(self.target_crs)
        
        return gdf
    
    def clip_to_bbox(
        self,
        gdf: gpd.GeoDataFrame,
        bbox: Tuple[float, float, float, float]
    ) -> gpd.GeoDataFrame:
        """
        Clip GeoDataFrame to bounding box.
        
        Args:
            gdf: Input GeoDataFrame
            bbox: Bounding box as (west, south, east, north)
            
        Returns:
            Clipped GeoDataFrame
        """
        bbox_poly = Polygon([
            (bbox[0], bbox[1]),  # SW
            (bbox[2], bbox[1]),  # SE
            (bbox[2], bbox[3]),  # NE
            (bbox[0], bbox[3]),  # NW
            (bbox[0], bbox[1])   # Close polygon
        ])
        
        # Create bbox GeoDataFrame
        bbox_gdf = gpd.GeoDataFrame([1], geometry=[bbox_poly], crs=self.target_crs)
        
        # Clip data
        clipped = gpd.clip(gdf, bbox_gdf)
        logger.info(f"Clipped data from {len(gdf)} to {len(clipped)} features")
        
        return clipped
    
    def create_grid(
        self,
        bbox: Tuple[float, float, float, float],
        grid_size: float = 0.01  # degrees
    ) -> gpd.GeoDataFrame:
        """
        Create a regular grid for spatial aggregation.
        
        Args:
            bbox: Bounding box as (west, south, east, north)
            grid_size: Grid cell size in degrees
            
        Returns:
            GeoDataFrame with grid cells
        """
        west, south, east, north = bbox
        
        # Create grid coordinates
        x_coords = np.arange(west, east + grid_size, grid_size)
        y_coords = np.arange(south, north + grid_size, grid_size)
        
        # Create grid polygons
        polygons = []
        grid_ids = []
        
        for i, x in enumerate(x_coords[:-1]):
            for j, y in enumerate(y_coords[:-1]):
                # Create polygon for grid cell
                poly = Polygon([
                    (x, y),
                    (x + grid_size, y),
                    (x + grid_size, y + grid_size),
                    (x, y + grid_size),
                    (x, y)
                ])
                polygons.append(poly)
                grid_ids.append(f"grid_{i}_{j}")
        
        # Create GeoDataFrame
        grid_gdf = gpd.GeoDataFrame({
            'grid_id': grid_ids,
            'geometry': polygons
        }, crs=self.target_crs)
        
        logger.info(f"Created grid with {len(grid_gdf)} cells")
        return grid_gdf


class RasterProcessor:
    """Handle raster data preprocessing."""
    
    def __init__(self, target_resolution: float = 0.001):
        """
        Initialize raster processor.
        
        Args:
            target_resolution: Target resolution in degrees
        """
        self.target_resolution = target_resolution
    
    def standardize_raster(
        self,
        input_path: str,
        output_path: str,
        bbox: Tuple[float, float, float, float],
        target_crs: str = 'EPSG:4326'
    ) -> str:
        """
        Standardize raster data: reproject, resample, and clip.
        
        Args:
            input_path: Path to input raster
            output_path: Path for output raster
            bbox: Bounding box for clipping
            target_crs: Target coordinate reference system
            
        Returns:
            Path to processed raster
        """
        with rasterio.open(input_path) as src:
            # Calculate new transform and dimensions
            west, south, east, north = bbox
            width = int((east - west) / self.target_resolution)
            height = int((north - south) / self.target_resolution)
            
            transform = from_bounds(west, south, east, north, width, height)
            
            # Prepare output array
            output_array = np.zeros((src.count, height, width), dtype=src.dtypes[0])
            
            # Reproject
            reproject(
                source=rasterio.band(src, range(1, src.count + 1)),
                destination=output_array,
                src_transform=src.transform,
                src_crs=src.crs,
                dst_transform=transform,
                dst_crs=target_crs,
                resampling=Resampling.bilinear
            )
            
            # Write output
            with rasterio.open(
                output_path, 'w',
                driver='GTiff',
                height=height,
                width=width,
                count=src.count,
                dtype=src.dtypes[0],
                crs=target_crs,
                transform=transform,
                compress='lzw'
            ) as dst:
                dst.write(output_array)
        
        logger.info(f"Standardized raster saved to {output_path}")
        return output_path
    
    def raster_to_points(
        self,
        raster_path: str,
        sample_factor: int = 10
    ) -> gpd.GeoDataFrame:
        """
        Convert raster to point data for analysis.
        
        Args:
            raster_path: Path to raster file
            sample_factor: Sampling factor to reduce data size
            
        Returns:
            GeoDataFrame with point data
        """
        with rasterio.open(raster_path) as src:
            # Read raster data
            array = src.read(1)  # Read first band
            transform = src.transform
            
            # Get coordinates
            height, width = array.shape
            rows, cols = np.mgrid[0:height:sample_factor, 0:width:sample_factor]
            
            # Convert to geographic coordinates
            xs, ys = rasterio.transform.xy(transform, rows, cols)
            xs = np.array(xs).flatten()
            ys = np.array(ys).flatten()
            values = array[rows, cols].flatten()
            
            # Remove no-data values
            mask = ~np.isnan(values)
            xs, ys, values = xs[mask], ys[mask], values[mask]
            
            # Create points
            points = [Point(x, y) for x, y in zip(xs, ys)]
            
            # Create GeoDataFrame
            gdf = gpd.GeoDataFrame({
                'value': values,
                'geometry': points
            }, crs=src.crs)
            
        logger.info(f"Converted raster to {len(gdf)} points")
        return gdf


class DataQualityChecker:
    """Check and ensure data quality."""
    
    def __init__(self):
        self.quality_report = {}
    
    def check_completeness(self, df: pd.DataFrame) -> Dict[str, float]:
        """
        Check data completeness for each column.
        
        Args:
            df: Input DataFrame
            
        Returns:
            Dictionary with completeness percentages
        """
        completeness = {}
        for col in df.columns:
            non_null_count = df[col].notna().sum()
            completeness[col] = (non_null_count / len(df)) * 100
        
        self.quality_report['completeness'] = completeness
        return completeness
    
    def check_geographic_coverage(
        self,
        gdf: gpd.GeoDataFrame,
        bbox: Tuple[float, float, float, float]
    ) -> Dict[str, float]:
        """
        Check geographic coverage of spatial data.
        
        Args:
            gdf: GeoDataFrame to check
            bbox: Expected bounding box
            
        Returns:
            Coverage statistics
        """
        # Calculate actual bounds
        actual_bounds = gdf.total_bounds
        west, south, east, north = bbox
        
        # Calculate coverage
        x_coverage = (actual_bounds[2] - actual_bounds[0]) / (east - west) * 100
        y_coverage = (actual_bounds[3] - actual_bounds[1]) / (north - south) * 100
        
        coverage_stats = {
            'x_coverage_percent': min(x_coverage, 100),
            'y_coverage_percent': min(y_coverage, 100),
            'feature_count': len(gdf)
        }
        
        self.quality_report['geographic_coverage'] = coverage_stats
        return coverage_stats
    
    def detect_outliers(
        self,
        df: pd.DataFrame,
        columns: List[str] = None,
        method: str = 'iqr'
    ) -> Dict[str, int]:
        """
        Detect outliers in numerical columns.
        
        Args:
            df: Input DataFrame
            columns: Columns to check (default: all numeric)
            method: Outlier detection method ('iqr' or 'zscore')
            
        Returns:
            Count of outliers per column
        """
        if columns is None:
            columns = df.select_dtypes(include=[np.number]).columns
        
        outlier_counts = {}
        
        for col in columns:
            if method == 'iqr':
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - 1.5 * IQR
                upper_bound = Q3 + 1.5 * IQR
                outliers = (df[col] < lower_bound) | (df[col] > upper_bound)
            else:  # zscore
                z_scores = np.abs((df[col] - df[col].mean()) / df[col].std())
                outliers = z_scores > 3
            
            outlier_counts[col] = outliers.sum()
        
        self.quality_report['outliers'] = outlier_counts
        return outlier_counts


class FeatureEngineer:
    """Create and engineer features for ML models."""
    
    def __init__(self):
        self.scalers = {}
    
    def create_disaster_features(
        self,
        satellite_gdf: gpd.GeoDataFrame,
        infrastructure_gdf: gpd.GeoDataFrame,
        population_gdf: gpd.GeoDataFrame,
        grid_gdf: gpd.GeoDataFrame
    ) -> gpd.GeoDataFrame:
        """
        Create comprehensive disaster risk features.
        
        Args:
            satellite_gdf: Satellite-derived features
            infrastructure_gdf: Infrastructure data
            population_gdf: Population data
            grid_gdf: Spatial grid for aggregation
            
        Returns:
            GeoDataFrame with engineered features
        """
        # Start with grid as base
        features_gdf = grid_gdf.copy()
        
        # Aggregate satellite features
        satellite_features = self._aggregate_satellite_features(
            satellite_gdf, grid_gdf
        )
        features_gdf = features_gdf.merge(
            satellite_features, on='grid_id', how='left'
        )
        
        # Aggregate infrastructure features
        infra_features = self._aggregate_infrastructure_features(
            infrastructure_gdf, grid_gdf
        )
        features_gdf = features_gdf.merge(
            infra_features, on='grid_id', how='left'
        )
        
        # Aggregate population features
        pop_features = self._aggregate_population_features(
            population_gdf, grid_gdf
        )
        features_gdf = features_gdf.merge(
            pop_features, on='grid_id', how='left'
        )
        
        # Create derived features
        features_gdf = self._create_derived_features(features_gdf)
        
        # Fill missing values
        features_gdf = self._handle_missing_values(features_gdf)
        
        logger.info(f"Created {len(features_gdf.columns)} features for {len(features_gdf)} grid cells")
        return features_gdf
    
    def _aggregate_satellite_features(
        self,
        satellite_gdf: gpd.GeoDataFrame,
        grid_gdf: gpd.GeoDataFrame
    ) -> pd.DataFrame:
        """Aggregate satellite features to grid cells."""
        # Spatial join
        joined = gpd.sjoin(satellite_gdf, grid_gdf, how='inner', predicate='within')
        
        # Aggregate features
        agg_funcs = {
            'NDWI': ['mean', 'max', 'std'],
            'MNDWI': ['mean', 'max', 'std'],
            'water_mask': ['sum', 'mean']
        }
        
        aggregated = joined.groupby('grid_id').agg(agg_funcs)
        
        # Flatten column names
        aggregated.columns = [f"{col[0]}_{col[1]}" for col in aggregated.columns]
        aggregated = aggregated.reset_index()
        
        return aggregated
    
    def _aggregate_infrastructure_features(
        self,
        infrastructure_gdf: gpd.GeoDataFrame,
        grid_gdf: gpd.GeoDataFrame
    ) -> pd.DataFrame:
        """Aggregate infrastructure features to grid cells."""
        infra_features = []
        
        for infra_type in ['roads', 'hospitals', 'schools', 'emergency_services']:
            if infra_type in infrastructure_gdf.columns:
                # Count features in each grid cell
                joined = gpd.sjoin(
                    infrastructure_gdf[infrastructure_gdf['type'] == infra_type],
                    grid_gdf,
                    how='inner',
                    predicate='within'
                )
                counts = joined.groupby('grid_id').size().reset_index(name=f'{infra_type}_count')
                infra_features.append(counts)
        
        # Merge all infrastructure counts
        result = grid_gdf[['grid_id']].copy()
        for feature_df in infra_features:
            result = result.merge(feature_df, on='grid_id', how='left')
        
        return result
    
    def _aggregate_population_features(
        self,
        population_gdf: gpd.GeoDataFrame,
        grid_gdf: gpd.GeoDataFrame
    ) -> pd.DataFrame:
        """Aggregate population features to grid cells."""
        # Spatial join
        joined = gpd.sjoin(population_gdf, grid_gdf, how='inner', predicate='within')
        
        # Aggregate population data
        pop_agg = joined.groupby('grid_id').agg({
            'population': ['sum', 'mean', 'max'],
            'population_density': ['mean', 'max']
        })
        
        # Flatten column names
        pop_agg.columns = [f"{col[0]}_{col[1]}" for col in pop_agg.columns]
        pop_agg = pop_agg.reset_index()
        
        return pop_agg
    
    def _create_derived_features(self, gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
        """Create derived features from existing ones."""
        # Vulnerability index (combination of population and infrastructure)
        if 'population_sum' in gdf.columns and 'hospitals_count' in gdf.columns:
            gdf['vulnerability_index'] = (
                gdf['population_sum'] / (gdf['hospitals_count'] + 1)
            )
        
        # Water risk score
        if 'MNDWI_mean' in gdf.columns and 'water_mask_sum' in gdf.columns:
            gdf['water_risk_score'] = (
                gdf['MNDWI_mean'] * 0.7 + gdf['water_mask_sum'] * 0.3
            )
        
        # Infrastructure accessibility
        infra_cols = [col for col in gdf.columns if col.endswith('_count')]
        if infra_cols:
            gdf['infrastructure_score'] = gdf[infra_cols].sum(axis=1)
        
        return gdf
    
    def _handle_missing_values(self, gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
        """Handle missing values in feature data."""
        numeric_cols = gdf.select_dtypes(include=[np.number]).columns
        
        for col in numeric_cols:
            if col != 'grid_id':
                # Fill with median for count features, 0 for others
                if '_count' in col:
                    gdf[col] = gdf[col].fillna(0)
                else:
                    gdf[col] = gdf[col].fillna(gdf[col].median())
        
        return gdf
    
    def scale_features(
        self,
        df: pd.DataFrame,
        feature_columns: List[str],
        scaler_type: str = 'robust'
    ) -> pd.DataFrame:
        """
        Scale numerical features.
        
        Args:
            df: Input DataFrame
            feature_columns: Columns to scale
            scaler_type: Type of scaler ('standard' or 'robust')
            
        Returns:
            DataFrame with scaled features
        """
        if scaler_type == 'standard':
            scaler = StandardScaler()
        else:
            scaler = RobustScaler()
        
        # Fit and transform
        scaled_features = scaler.fit_transform(df[feature_columns])
        
        # Create new DataFrame with scaled features
        scaled_df = df.copy()
        scaled_df[feature_columns] = scaled_features
        
        # Store scaler for later use
        self.scalers[scaler_type] = scaler
        
        logger.info(f"Scaled {len(feature_columns)} features using {scaler_type} scaler")
        return scaled_df


class DataPreprocessingPipeline:
    """Main preprocessing pipeline orchestrator."""
    
    def __init__(self, config: Dict):
        """Initialize preprocessing pipeline with configuration."""
        self.config = config
        self.geo_processor = GeospatialProcessor(config.get('target_crs', 'EPSG:4326'))
        self.raster_processor = RasterProcessor(config.get('target_resolution', 0.001))
        self.quality_checker = DataQualityChecker()
        self.feature_engineer = FeatureEngineer()
        
    def process_all_data(
        self,
        input_paths: Dict[str, str],
        output_dir: str,
        bbox: Tuple[float, float, float, float]
    ) -> Dict[str, str]:
        """
        Process all collected data through the preprocessing pipeline.
        
        Args:
            input_paths: Dictionary of input file paths
            output_dir: Output directory for processed data
            bbox: Bounding box for the study area
            
        Returns:
            Dictionary of processed data file paths
        """
        output_paths = {}
        
        # Create output directory
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        try:
            # Process vector data
            processed_vector_data = {}
            
            for data_type, path in input_paths.items():
                if data_type.startswith('osm_') and path.endswith('.geojson'):
                    logger.info(f"Processing {data_type}...")
                    
                    # Read and process vector data
                    gdf = gpd.read_file(path)
                    gdf = self.geo_processor.standardize_crs(gdf)
                    gdf = self.geo_processor.clip_to_bbox(gdf, bbox)
                    
                    # Quality check
                    coverage_stats = self.quality_checker.check_geographic_coverage(gdf, bbox)
                    logger.info(f"{data_type} coverage: {coverage_stats}")
                    
                    # Save processed data
                    output_path = f"{output_dir}/{data_type}_processed.geojson"
                    gdf.to_file(output_path, driver='GeoJSON')
                    output_paths[data_type] = output_path
                    processed_vector_data[data_type] = gdf
            
            # Process raster data
            if 'satellite' in input_paths:
                logger.info("Processing satellite data...")
                satellite_output = f"{output_dir}/satellite_processed.tif"
                self.raster_processor.standardize_raster(
                    input_paths['satellite'],
                    satellite_output,
                    bbox
                )
                output_paths['satellite'] = satellite_output
                
                # Convert to points for analysis
                satellite_points = self.raster_processor.raster_to_points(satellite_output)
                satellite_points_path = f"{output_dir}/satellite_points.geojson"
                satellite_points.to_file(satellite_points_path, driver='GeoJSON')
                output_paths['satellite_points'] = satellite_points_path
            
            # Create spatial grid
            logger.info("Creating spatial grid...")
            grid_gdf = self.geo_processor.create_grid(
                bbox, self.config.get('grid_size', 0.01)
            )
            grid_path = f"{output_dir}/spatial_grid.geojson"
            grid_gdf.to_file(grid_path, driver='GeoJSON')
            output_paths['spatial_grid'] = grid_path
            
            # Feature engineering
            logger.info("Engineering features...")
            if all(key in processed_vector_data for key in ['osm_roads', 'osm_hospitals']):
                # Combine infrastructure data
                infrastructure_gdf = pd.concat([
                    processed_vector_data['osm_roads'].assign(type='roads'),
                    processed_vector_data['osm_hospitals'].assign(type='hospitals'),
                    processed_vector_data.get('osm_schools', gpd.GeoDataFrame()).assign(type='schools'),
                    processed_vector_data.get('osm_emergency_services', gpd.GeoDataFrame()).assign(type='emergency')
                ], ignore_index=True)
                
                # Create placeholder population data (in real implementation, use actual population data)
                population_gdf = grid_gdf.copy()
                population_gdf['population'] = np.random.randint(0, 1000, len(population_gdf))
                population_gdf['population_density'] = population_gdf['population'] / 1.0  # per sq km
                
                # Engineer features
                if 'satellite_points' in output_paths:
                    satellite_gdf = gpd.read_file(output_paths['satellite_points'])
                    
                    features_gdf = self.feature_engineer.create_disaster_features(
                        satellite_gdf,
                        infrastructure_gdf,
                        population_gdf,
                        grid_gdf
                    )
                    
                    # Scale features
                    feature_columns = [col for col in features_gdf.columns 
                                     if col not in ['grid_id', 'geometry']]
                    numeric_columns = features_gdf[feature_columns].select_dtypes(include=[np.number]).columns
                    
                    features_gdf = self.feature_engineer.scale_features(
                        features_gdf, numeric_columns.tolist()
                    )
                    
                    # Save engineered features
                    features_path = f"{output_dir}/engineered_features.geojson"
                    features_gdf.to_file(features_path, driver='GeoJSON')
                    output_paths['features'] = features_path
            
            # Generate quality report
            quality_report_path = f"{output_dir}/quality_report.json"
            with open(quality_report_path, 'w') as f:
                import json
                json.dump(self.quality_checker.quality_report, f, indent=2)
            output_paths['quality_report'] = quality_report_path
            
            logger.info(f"Preprocessing completed. Files saved to {output_dir}")
            return output_paths
            
        except Exception as e:
            logger.error(f"Preprocessing failed: {e}")
            raise


def main():
    """Example usage of the preprocessing pipeline."""
    # Configuration
    config = {
        'target_crs': 'EPSG:4326',
        'target_resolution': 0.001,
        'grid_size': 0.01
    }
    
    # Example input paths (would come from data collection)
    input_paths = {
        'osm_roads': './data/raw/osm_roads.geojson',
        'osm_hospitals': './data/raw/osm_hospitals.geojson',
        'satellite': './data/raw/sentinel_data.tif'
    }
    
    # Study area (example: Florida)
    bbox = (-87.6349, 24.5210, -79.9743, 31.0009)
    output_dir = './data/processed/florida_2023'
    
    # Initialize and run pipeline
    pipeline = DataPreprocessingPipeline(config)
    
    try:
        output_paths = pipeline.process_all_data(input_paths, output_dir, bbox)
        print("Preprocessing completed successfully!")
        print("Output files:")
        for source, path in output_paths.items():
            print(f"  {source}: {path}")
    except Exception as e:
        print(f"Preprocessing failed: {e}")


if __name__ == "__main__":
    main()
