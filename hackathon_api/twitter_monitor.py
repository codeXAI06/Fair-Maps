import tweepy
import os
import re
from datetime import datetime, timedelta
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class TwitterMonitor:
    def __init__(self):
        self.bearer_token = os.getenv("TWITTER_BEARER_TOKEN")
        if not self.bearer_token:
            logger.warning("Twitter Bearer Token not found. Twitter monitoring disabled.")
            self.client = None
        else:
            self.client = tweepy.Client(bearer_token=self.bearer_token)
        
        # Disaster-related keywords
        self.disaster_keywords = {
            'earthquake': ['earthquake', 'quake', 'tremor', 'seismic'],
            'flood': ['flood', 'flooding', 'deluge', 'inundation', 'overflow'],
            'hurricane': ['hurricane', 'typhoon', 'cyclone', 'storm'],
            'wildfire': ['wildfire', 'forest fire', 'bushfire', 'fire outbreak'],
            'tornado': ['tornado', 'twister', 'funnel cloud'],
            'tsunami': ['tsunami', 'tidal wave'],
            'landslide': ['landslide', 'mudslide', 'rockslide'],
            'drought': ['drought', 'water shortage', 'dry spell'],
            'blizzard': ['blizzard', 'snowstorm', 'ice storm']
        }
    
    def search_disaster_tweets(self, max_results: int = 50) -> List[Dict[str, Any]]:
        """Search for recent disaster-related tweets"""
        if not self.client:
            return self._get_mock_twitter_data()
        
        try:
            # Build search query
            all_keywords = []
            for disaster_type, keywords in self.disaster_keywords.items():
                all_keywords.extend(keywords)
            
            # Search for tweets with disaster keywords
            query = " OR ".join([f'"{keyword}"' for keyword in all_keywords[:10]])  # Limit to avoid query length issues
            query += " -is:retweet lang:en"
            
            tweets = self.client.search_recent_tweets(
                query=query,
                max_results=max_results,
                tweet_fields=['created_at', 'public_metrics', 'context_annotations', 'geo'],
                user_fields=['location', 'verified'],
                expansions=['author_id', 'geo.place_id']
            )
            
            if not tweets.data:
                return []
            
            processed_tweets = []
            for tweet in tweets.data:
                disaster_info = self._extract_disaster_info(tweet)
                if disaster_info:
                    processed_tweets.append(disaster_info)
            
            return processed_tweets
            
        except Exception as e:
            logger.error(f"Error searching Twitter: {e}")
            return self._get_mock_twitter_data()
    
    def _extract_disaster_info(self, tweet) -> Dict[str, Any]:
        """Extract disaster information from a tweet"""
        text = tweet.text.lower()
        
        # Determine disaster type
        disaster_type = 'unknown'
        confidence = 0.5
        
        for d_type, keywords in self.disaster_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    disaster_type = d_type
                    confidence = min(0.9, 0.6 + (tweet.public_metrics['like_count'] / 100))
                    break
            if disaster_type != 'unknown':
                break
        
        # Extract location (this is simplified - in production, you'd use more sophisticated NLP)
        location = self._extract_location_from_text(text)
        
        # Determine severity based on keywords
        severity = self._determine_severity(text)
        
        return {
            'tweet_id': tweet.id,
            'text': tweet.text,
            'disaster_type': disaster_type,
            'severity': severity,
            'confidence': confidence,
            'location': location,
            'created_at': tweet.created_at,
            'metrics': tweet.public_metrics,
            'source': 'twitter'
        }
    
    def _extract_location_from_text(self, text: str) -> Dict[str, float]:
        """Extract location from tweet text (simplified implementation)"""
        # This is a simplified implementation. In production, you'd use:
        # - Named Entity Recognition (NER)
        # - Geocoding services
        # - Twitter's geo data when available
        
        # For now, return some default coordinates based on common disaster-prone areas
        location_keywords = {
            'california': {'lat': 34.0522, 'lng': -118.2437},
            'florida': {'lat': 27.7663, 'lng': -82.6404},
            'tokyo': {'lat': 35.6762, 'lng': 139.6503},
            'philippines': {'lat': 12.8797, 'lng': 121.7740},
            'indonesia': {'lat': -6.2088, 'lng': 106.8456},
            'bangladesh': {'lat': 23.6850, 'lng': 90.3563},
            'nepal': {'lat': 27.7172, 'lng': 85.3240},
            'chile': {'lat': -33.4489, 'lng': -70.6693},
            'new zealand': {'lat': -36.8485, 'lng': 174.7633},
            'haiti': {'lat': 18.9712, 'lng': -72.2852}
        }
        
        for location, coords in location_keywords.items():
            if location in text:
                return coords
        
        # Default to approximate center of disaster-prone regions
        return {'lat': 25.0, 'lng': 0.0}
    
    def _determine_severity(self, text: str) -> str:
        """Determine severity based on text content"""
        high_severity_words = ['catastrophic', 'devastating', 'massive', 'major', 'severe', 'emergency', 'critical', 'urgent']
        medium_severity_words = ['moderate', 'significant', 'notable', 'warning', 'alert']
        
        text_lower = text.lower()
        
        for word in high_severity_words:
            if word in text_lower:
                return 'high'
        
        for word in medium_severity_words:
            if word in text_lower:
                return 'medium'
        
        return 'low'
    
    def _get_mock_twitter_data(self) -> List[Dict[str, Any]]:
        """Return mock Twitter data for demonstration when API is not available"""
        mock_data = [
            {
                'tweet_id': '1234567890',
                'text': 'Major earthquake hits California coast, magnitude 6.8 reported',
                'disaster_type': 'earthquake',
                'severity': 'high',
                'confidence': 0.85,
                'location': {'lat': 34.0522, 'lng': -118.2437},
                'created_at': datetime.utcnow() - timedelta(minutes=30),
                'metrics': {'like_count': 45, 'retweet_count': 23},
                'source': 'twitter_mock'
            },
            {
                'tweet_id': '1234567891',
                'text': 'Flooding reported in downtown area, roads closed',
                'disaster_type': 'flood',
                'severity': 'medium',
                'confidence': 0.72,
                'location': {'lat': 25.7617, 'lng': -80.1918},
                'created_at': datetime.utcnow() - timedelta(hours=1),
                'metrics': {'like_count': 23, 'retweet_count': 12},
                'source': 'twitter_mock'
            },
            {
                'tweet_id': '1234567892',
                'text': 'Wildfire spreading rapidly near residential areas, evacuations underway',
                'disaster_type': 'wildfire',
                'severity': 'high',
                'confidence': 0.91,
                'location': {'lat': 37.7749, 'lng': -122.4194},
                'created_at': datetime.utcnow() - timedelta(hours=2),
                'metrics': {'like_count': 67, 'retweet_count': 45},
                'source': 'twitter_mock'
            }
        ]
        return mock_data
    
    def get_disaster_events(self) -> List[Dict[str, Any]]:
        """Get processed disaster events ready for database insertion"""
        if not self.bearer_token:
            # Use mock data when API is not available
            mock_tweets = self._get_mock_twitter_data()
            events = []
            
            for tweet_data in mock_tweets:
                event = {
                    'disaster_type': tweet_data['disaster_type'],
                    'severity': tweet_data['severity'],
                    'latitude': tweet_data['location']['lat'],
                    'longitude': tweet_data['location']['lng'],
                    'description': tweet_data['text'],
                    'source': 'twitter_mock',
                    'external_id': f"twitter_{tweet_data['tweet_id']}",
                    'timestamp': tweet_data['created_at'],
                    'affected_population': self._estimate_affected_population(tweet_data['severity']),
                    'status': 'active'
                }
                events.append(event)
            
            return events
        
        # If we have a real API token, we would fetch and process real tweets here
        # For now, return empty list when API is available but not implemented
        return []
    
    def _estimate_affected_population(self, severity: str) -> int:
        """Estimate affected population based on disaster severity"""
        population_estimates = {
            'low': 500,
            'medium': 2000,
            'high': 10000
        }
        return population_estimates.get(severity, 1000)
