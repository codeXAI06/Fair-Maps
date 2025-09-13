"""
Data Collection Module for Fair Maps
====================================

This module handles data collection from various sources:
- Satellite imagery (Google Earth Engine, Sentinel)
- OpenStreetMap data
- Crowdsourced reports
- Census and demographic data
"""

import os
import ee
import requests
import geopandas as gpd
import pandas as pd
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SatelliteDataCollector:
    """Collect satellite imagery from Google Earth Engine."""
    
    def __init__(self, service_account_path: Optional[str] = None):
        """Initialize Google Earth Engine."""
        try:
            if service_account_path:
                credentials = ee.ServiceAccountCredentials(
                    email=None,
                    key_file=service_account_path
                )
                ee.Initialize(credentials)
            else:
                ee.Initialize()
            logger.info("Google Earth Engine initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Google Earth Engine: {e}")
            raise
    
    def get_sentinel2_data(
        self,
        bbox: Tuple[float, float, float, float],
        start_date: str,
        end_date: str,
        cloud_cover_threshold: float = 20.0
    ) -> ee.ImageCollection:
        """
        Collect Sentinel-2 satellite imagery for a given bounding box and date range.
        
        Args:
            bbox: Bounding box as (west, south, east, north)
            start_date: Start date in 'YYYY-MM-DD' format
            end_date: End date in 'YYYY-MM-DD' format
            cloud_cover_threshold: Maximum cloud cover percentage
            
        Returns:
            Earth Engine ImageCollection
        """
        geometry = ee.Geometry.Rectangle(bbox)
        
        collection = (ee.ImageCollection('COPERNICUS/S2_SR')
                     .filterBounds(geometry)
                     .filterDate(start_date, end_date)
                     .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', cloud_cover_threshold)))
        
        logger.info(f"Found {collection.size().getInfo()} Sentinel-2 images")
        return collection
    
    def get_flood_detection_indices(self, image: ee.Image) -> ee.Image:
        """
        Calculate water detection indices for flood monitoring.
        
        Args:
            image: Sentinel-2 image
            
        Returns:
            Image with water indices
        """
        # Normalized Difference Water Index (NDWI)
        ndwi = image.normalizedDifference(['B3', 'B8']).rename('NDWI')
        
        # Modified NDWI
        mndwi = image.normalizedDifference(['B3', 'B11']).rename('MNDWI')
        
        # Water mask (simple threshold-based)
        water_mask = mndwi.gt(0.3).rename('water_mask')
        
        return image.addBands([ndwi, mndwi, water_mask])


class OpenStreetMapCollector:
    """Collect infrastructure data from OpenStreetMap."""
    
    def __init__(self):
        self.overpass_url = "http://overpass-api.de/api/interpreter"
    
    def get_infrastructure_data(
        self,
        bbox: Tuple[float, float, float, float],
        features: List[str] = None
    ) -> Dict[str, gpd.GeoDataFrame]:
        """
        Collect infrastructure data from OpenStreetMap.
        
        Args:
            bbox: Bounding box as (west, south, east, north)
            features: List of features to collect (roads, hospitals, schools, etc.)
            
        Returns:
            Dictionary of GeoDataFrames for each feature type
        """
        if features is None:
            features = ['roads', 'hospitals', 'schools', 'emergency_services']
        
        results = {}
        
        for feature in features:
            try:
                gdf = self._get_feature_data(bbox, feature)
                results[feature] = gdf
                logger.info(f"Collected {len(gdf)} {feature} features")
            except Exception as e:
                logger.error(f"Failed to collect {feature} data: {e}")
                results[feature] = gpd.GeoDataFrame()
        
        return results
    
    def _get_feature_data(
        self,
        bbox: Tuple[float, float, float, float],
        feature_type: str
    ) -> gpd.GeoDataFrame:
        """Get specific feature data using Overpass API."""
        
        queries = {
            'roads': """
                [out:json][timeout:25];
                (
                  way["highway"~"^(motorway|trunk|primary|secondary|tertiary)$"]({},{},{},{});
                );
                out geom;
            """,
            'hospitals': """
                [out:json][timeout:25];
                (
                  node["amenity"="hospital"]({},{},{},{});
                  way["amenity"="hospital"]({},{},{},{});
                );
                out geom;
            """,
            'schools': """
                [out:json][timeout:25];
                (
                  node["amenity"="school"]({},{},{},{});
                  way["amenity"="school"]({},{},{},{});
                );
                out geom;
            """,
            'emergency_services': """
                [out:json][timeout:25];
                (
                  node["amenity"~"^(fire_station|police)$"]({},{},{},{});
                  way["amenity"~"^(fire_station|police)$"]({},{},{},{});
                );
                out geom;
            """
        }
        
        query = queries.get(feature_type, queries['roads'])
        formatted_query = query.format(*bbox, *bbox)  # Some queries need bbox twice
        
        response = requests.post(self.overpass_url, data=formatted_query)
        response.raise_for_status()
        
        # Convert to GeoDataFrame (simplified - you'd want more robust conversion)
        data = response.json()
        # Implementation would depend on the specific structure needed
        return gpd.GeoDataFrame()  # Placeholder


class CrowdsourcedDataCollector:
    """Collect crowdsourced disaster reports."""
    
    def __init__(self, kobo_api_token: Optional[str] = None):
        self.kobo_api_token = kobo_api_token
        self.kobo_base_url = "https://kf.kobotoolbox.org/api/v2"
    
    def collect_kobo_surveys(self, form_id: str) -> pd.DataFrame:
        """
        Collect survey data from KoboToolbox.
        
        Args:
            form_id: KoboToolbox form identifier
            
        Returns:
            DataFrame with survey responses
        """
        if not self.kobo_api_token:
            logger.warning("No KoboToolbox API token provided")
            return pd.DataFrame()
        
        headers = {'Authorization': f'Token {self.kobo_api_token}'}
        url = f"{self.kobo_base_url}/assets/{form_id}/data/"
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            
            data = response.json()
            df = pd.DataFrame(data.get('results', []))
            
            logger.info(f"Collected {len(df)} survey responses")
            return df
            
        except Exception as e:
            logger.error(f"Failed to collect KoboToolbox data: {e}")
            return pd.DataFrame()
    
    def collect_social_media_reports(
        self,
        bbox: Tuple[float, float, float, float],
        keywords: List[str],
        api_credentials: Dict[str, str]
    ) -> pd.DataFrame:
        """
        Collect disaster-related social media posts.
        
        Args:
            bbox: Geographic bounding box
            keywords: Disaster-related keywords to search for
            api_credentials: Social media API credentials
            
        Returns:
            DataFrame with social media reports
        """
        # Placeholder for Twitter API integration
        # Would use tweepy or similar library
        logger.info("Social media collection not implemented yet")
        return pd.DataFrame()


class DemographicDataCollector:
    """Collect demographic and census data."""
    
    def __init__(self):
        self.worldpop_base_url = "https://www.worldpop.org/rest/data"
    
    def get_population_data(
        self,
        country_code: str,
        year: int = 2020
    ) -> str:
        """
        Get population density data from WorldPop.
        
        Args:
            country_code: ISO3 country code
            year: Data year
            
        Returns:
            URL to download population raster data
        """
        # This would typically involve API calls to WorldPop or similar services
        # Placeholder implementation
        logger.info(f"Population data collection for {country_code} in {year}")
        return f"worldpop_population_{country_code}_{year}.tif"
    
    def get_census_data(self, region: str) -> pd.DataFrame:
        """
        Collect census data for demographic analysis.
        
        Args:
            region: Geographic region identifier
            
        Returns:
            DataFrame with census data
        """
        # Placeholder for census data collection
        # Would integrate with national statistics APIs
        logger.info(f"Census data collection for {region}")
        return pd.DataFrame()


class DataCollectionOrchestrator:
    """Orchestrate data collection from all sources."""
    
    def __init__(self, config: Dict):
        """Initialize all data collectors."""
        self.config = config
        self.satellite_collector = SatelliteDataCollector(
            config.get('gee_service_account_path')
        )
        self.osm_collector = OpenStreetMapCollector()
        self.crowd_collector = CrowdsourcedDataCollector(
            config.get('kobo_api_token')
        )
        self.demo_collector = DemographicDataCollector()
    
    def collect_all_data(
        self,
        bbox: Tuple[float, float, float, float],
        date_range: Tuple[str, str],
        output_dir: str
    ) -> Dict[str, str]:
        """
        Collect all data sources for a given region and time period.
        
        Args:
            bbox: Geographic bounding box
            date_range: (start_date, end_date) tuple
            output_dir: Directory to save collected data
            
        Returns:
            Dictionary with paths to collected data files
        """
        output_paths = {}
        
        # Create output directory
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        try:
            # Collect satellite data
            logger.info("Collecting satellite imagery...")
            sentinel_data = self.satellite_collector.get_sentinel2_data(
                bbox, date_range[0], date_range[1]
            )
            # Save satellite data (implementation needed)
            output_paths['satellite'] = f"{output_dir}/sentinel_data.tif"
            
            # Collect OSM data
            logger.info("Collecting OpenStreetMap data...")
            osm_data = self.osm_collector.get_infrastructure_data(bbox)
            for feature_type, gdf in osm_data.items():
                if not gdf.empty:
                    path = f"{output_dir}/osm_{feature_type}.geojson"
                    gdf.to_file(path, driver='GeoJSON')
                    output_paths[f'osm_{feature_type}'] = path
            
            # Collect crowdsourced data
            logger.info("Collecting crowdsourced data...")
            if 'kobo_form_id' in self.config:
                survey_data = self.crowd_collector.collect_kobo_surveys(
                    self.config['kobo_form_id']
                )
                if not survey_data.empty:
                    path = f"{output_dir}/survey_data.csv"
                    survey_data.to_csv(path, index=False)
                    output_paths['surveys'] = path
            
            # Collect demographic data
            logger.info("Collecting demographic data...")
            if 'country_code' in self.config:
                pop_data_url = self.demo_collector.get_population_data(
                    self.config['country_code']
                )
                output_paths['population'] = pop_data_url
            
            logger.info(f"Data collection completed. Files saved to {output_dir}")
            return output_paths
            
        except Exception as e:
            logger.error(f"Data collection failed: {e}")
            raise


def main():
    """Example usage of the data collection system."""
    # Configuration
    config = {
        'gee_service_account_path': None,  # Path to GEE service account JSON
        'kobo_api_token': None,  # KoboToolbox API token
        'kobo_form_id': 'example_form_id',
        'country_code': 'USA'
    }
    
    # Define region of interest (example: Florida)
    bbox = (-87.6349, 24.5210, -79.9743, 31.0009)  # (west, south, east, north)
    date_range = ('2023-01-01', '2023-12-31')
    output_dir = './data/raw/florida_2023'
    
    # Initialize orchestrator and collect data
    orchestrator = DataCollectionOrchestrator(config)
    
    try:
        output_paths = orchestrator.collect_all_data(bbox, date_range, output_dir)
        print("Data collection completed successfully!")
        print("Output files:")
        for source, path in output_paths.items():
            print(f"  {source}: {path}")
    except Exception as e:
        print(f"Data collection failed: {e}")


if __name__ == "__main__":
    main()
