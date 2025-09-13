import React, { useEffect, useState, useRef } from 'react';
import { MapContainer, TileLayer, Marker, Popup, Circle, LayersControl } from 'react-leaflet';
import { useApp } from '../contexts/AppContext';
import {
  AdjustmentsHorizontalIcon,
  MagnifyingGlassIcon,
  ExclamationTriangleIcon,
  MapPinIcon
} from '@heroicons/react/24/outline';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';

// Fix default marker icons in react-leaflet
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
});

// Sample disaster data as fallback
const sampleDisasters = [
  {
    id: 1,
    type: 'Earthquake',
    magnitude: 7.2,
    location: 'Pacific Ring of Fire',
    coordinates: [35.6762, 139.6503], // Tokyo
    timestamp: '2024-01-15T10:30:00Z',
    riskLevel: 'high',
    affectedPopulation: 2500000,
    prediction: {
      confidence: 0.87,
      timeToEvent: '2-4 hours',
      severity: 'Major'
    }
  },
  {
    id: 2,
    type: 'Flood',
    severity: 'medium',
    location: 'Bangladesh Delta',
    coordinates: [23.6850, 90.3563], // Dhaka
    timestamp: '2024-01-15T08:15:00Z',
    riskLevel: 'medium',
    affectedPopulation: 1200000,
    prediction: {
      confidence: 0.73,
      timeToEvent: '6-12 hours',
      severity: 'Moderate'
    }
  },
  {
    id: 3,
    type: 'Hurricane',
    category: 3,
    location: 'Atlantic Basin',
    coordinates: [25.7617, -80.1918], // Miami
    timestamp: '2024-01-15T12:00:00Z',
    riskLevel: 'high',
    affectedPopulation: 850000,
    prediction: {
      confidence: 0.92,
      timeToEvent: '24-48 hours',
      severity: 'Major'
    }
  }
];

const riskColors = {
  high: '#EF4444',
  medium: '#F59E0B',
  low: '#10B981'
};

function DisasterMap() {
  const { state, actions } = useApp();
  const [disasters, setDisasters] = useState(sampleDisasters);
  const [filters, setFilters] = useState({
    riskLevel: 'all',
    disasterType: 'all',
    timeRange: '24h'
  });
  const [searchQuery, setSearchQuery] = useState('');
  const [showPredictions, setShowPredictions] = useState(true);
  const [loading, setLoading] = useState(false);
  const mapRef = useRef();

  // Fetch disasters when component mounts
  useEffect(() => {
    const fetchDisasters = async () => {
      try {
        setLoading(true);
        const response = await fetch('http://localhost:8000/api/disasters');
        if (response.ok) {
          const apiData = await response.json();
          console.log('API Data received:', apiData);
          if (apiData && apiData.length > 0) {
            setDisasters(apiData);
          }
        }
      } catch (error) {
        console.warn('API fetch failed, using sample data:', error);
        // Keep sample data as fallback
      } finally {
        setLoading(false);
      }
    };

    fetchDisasters();
  }, []);

  const filteredDisasters = disasters.filter(disaster => {
    const matchesRisk = filters.riskLevel === 'all' || 
                       disaster.riskLevel === filters.riskLevel || 
                       disaster.severity === filters.riskLevel;
    const matchesType = filters.disasterType === 'all' || 
                       disaster.type?.toLowerCase() === filters.disasterType ||
                       disaster.disaster_type?.toLowerCase() === filters.disasterType;
    const matchesSearch = (disaster.location || disaster.description || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
                         (disaster.type || disaster.disaster_type || '').toLowerCase().includes(searchQuery.toLowerCase());
    
    return matchesRisk && matchesType && matchesSearch;
  });

  const getMarkerColor = (riskLevel) => {
    return riskColors[riskLevel] || '#6B7280';
  };

  const formatTimestamp = (timestamp) => {
    return new Date(timestamp).toLocaleString();
  };

  const isValidCoordinate = (lat, lng) => {
    return lat !== undefined && lng !== undefined && 
           lat !== null && lng !== null &&
           !isNaN(lat) && !isNaN(lng) &&
           lat >= -90 && lat <= 90 &&
           lng >= -180 && lng <= 180;
  };

  return (
    <div className="h-screen w-full flex flex-col">
      {/* Header Controls */}
      <div className="bg-white shadow-sm border-b border-gray-200 p-4 flex-shrink-0">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between space-y-4 lg:space-y-0">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Interactive Disaster Map</h1>
            <p className="text-sm text-gray-500">
              Real-time disaster monitoring and prediction visualization 
              {loading && " (Loading...)"}
            </p>
          </div>
          
          <div className="flex flex-col sm:flex-row space-y-2 sm:space-y-0 sm:space-x-4">
            {/* Search */}
            <div className="relative">
              <MagnifyingGlassIcon className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
              <input
                type="text"
                placeholder="Search locations..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
              />
            </div>

            {/* Filters */}
            <select
              value={filters.riskLevel}
              onChange={(e) => setFilters(prev => ({ ...prev, riskLevel: e.target.value }))}
              className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500"
            >
              <option value="all">All Risk Levels</option>
              <option value="high">High Risk</option>
              <option value="medium">Medium Risk</option>
              <option value="low">Low Risk</option>
            </select>

            <select
              value={filters.disasterType}
              onChange={(e) => setFilters(prev => ({ ...prev, disasterType: e.target.value }))}
              className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500"
            >
              <option value="all">All Types</option>
              <option value="earthquake">Earthquake</option>
              <option value="flood">Flood</option>
              <option value="hurricane">Hurricane</option>
              <option value="wildfire">Wildfire</option>
              <option value="tsunami">Tsunami</option>
            </select>

            <button
              onClick={() => setShowPredictions(!showPredictions)}
              className={`px-4 py-2 rounded-lg transition-colors ${
                showPredictions 
                  ? 'bg-blue-600 text-white' 
                  : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
              }`}
            >
              {showPredictions ? 'Hide' : 'Show'} Predictions
            </button>
          </div>
        </div>
      </div>

      {/* Map Container with explicit height */}
      <div className="flex-1" style={{ height: 'calc(100vh - 120px)', minHeight: '500px' }}>
        <MapContainer
          center={[20.0, 0.0]}
          zoom={2}
          style={{ height: '100%', width: '100%' }}
          ref={mapRef}
        >
          <LayersControl position="topright">
            <LayersControl.BaseLayer checked name="OpenStreetMap">
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
            </LayersControl.BaseLayer>
            
            <LayersControl.BaseLayer name="Satellite">
              <TileLayer
                attribution='&copy; <a href="https://www.esri.com/">Esri</a>'
                url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
              />
            </LayersControl.BaseLayer>

            <LayersControl.Overlay checked name="Disaster Markers">
              <>
                {filteredDisasters.map((disaster) => {
                  // Handle both sample data format and API data format
                  let position;
                  if (disaster.coordinates && Array.isArray(disaster.coordinates)) {
                    position = disaster.coordinates;
                  } else if (disaster.latitude !== undefined && disaster.longitude !== undefined) {
                    position = [disaster.latitude, disaster.longitude];
                  } else {
                    return null; // Skip if no valid coordinates
                  }
                  
                  const disasterType = disaster.type || disaster.disaster_type || 'Unknown';
                  const riskLevel = disaster.riskLevel || disaster.severity || 'medium';
                  const location = disaster.location || disaster.description || 'Unknown location';
                  const affectedPop = disaster.affectedPopulation || disaster.affected_population || 0;
                  
                  // Skip if no valid position - more thorough validation
                  if (!position || position.length !== 2 || 
                      typeof position[0] !== 'number' || typeof position[1] !== 'number' ||
                      isNaN(position[0]) || isNaN(position[1]) ||
                      position[0] < -90 || position[0] > 90 ||
                      position[1] < -180 || position[1] > 180) {
                    return null;
                  }
                  
                  return (
                    <Marker
                      key={disaster.id}
                      position={position}
                    >
                      <Popup className="disaster-popup">
                        <div className="p-2 min-w-[250px]">
                          <div className="flex items-center space-x-2 mb-2">
                            <ExclamationTriangleIcon className="h-5 w-5 text-red-500" />
                            <h3 className="font-bold text-lg">{disasterType}</h3>
                            <span className={`px-2 py-1 rounded text-xs font-medium ${
                              riskLevel === 'high' ? 'bg-red-100 text-red-800' :
                              riskLevel === 'medium' ? 'bg-yellow-100 text-yellow-800' :
                              'bg-green-100 text-green-800'
                            }`}>
                              {riskLevel.toUpperCase()} RISK
                            </span>
                          </div>
                          
                          <div className="space-y-2 text-sm">
                            <div><strong>Location:</strong> {location}</div>
                            <div><strong>Affected Population:</strong> {affectedPop.toLocaleString()}</div>
                            <div><strong>Detected:</strong> {formatTimestamp(disaster.timestamp)}</div>
                            
                            {showPredictions && disaster.prediction && (
                              <div className="mt-3 p-2 bg-blue-50 rounded">
                                <h4 className="font-medium text-blue-900 mb-1">AI Prediction</h4>
                                <div><strong>Confidence:</strong> {(disaster.prediction.confidence * 100).toFixed(1)}%</div>
                                <div><strong>Time to Event:</strong> {disaster.prediction.timeToEvent}</div>
                                <div><strong>Severity:</strong> {disaster.prediction.severity}</div>
                              </div>
                            )}
                          </div>
                          
                          <button
                            onClick={() => actions.setSelectedDisaster(disaster)}
                            className="mt-3 w-full btn-primary text-sm"
                          >
                            View Details
                          </button>
                        </div>
                      </Popup>
                    </Marker>
                  );
                })}
              </>
            </LayersControl.Overlay>

            {showPredictions && (
              <LayersControl.Overlay checked name="Risk Areas">
                <>
                  {filteredDisasters.map((disaster) => {
                    // Handle both sample data format and API data format
                    let position;
                    if (disaster.coordinates && Array.isArray(disaster.coordinates)) {
                      position = disaster.coordinates;
                    } else if (disaster.latitude !== undefined && disaster.longitude !== undefined) {
                      position = [disaster.latitude, disaster.longitude];
                    } else {
                      return null; // Skip if no valid coordinates
                    }
                    
                    const riskLevel = disaster.riskLevel || disaster.severity || 'medium';
                    
                    // Skip if no valid position
                    if (!position || position.length !== 2 || 
                        typeof position[0] !== 'number' || typeof position[1] !== 'number' ||
                        isNaN(position[0]) || isNaN(position[1]) ||
                        position[0] < -90 || position[0] > 90 ||
                        position[1] < -180 || position[1] > 180) {
                      return null;
                    }
                    
                    return (
                      <Circle
                        key={`circle-${disaster.id}`}
                        center={position}
                        radius={riskLevel === 'high' ? 50000 : riskLevel === 'medium' ? 30000 : 15000}
                        pathOptions={{
                          color: getMarkerColor(riskLevel),
                          fillColor: getMarkerColor(riskLevel),
                          fillOpacity: 0.1,
                          weight: 2
                        }}
                      />
                    );
                  })}
                </>
              </LayersControl.Overlay>
            )}
          </LayersControl>
        </MapContainer>

        {/* Legend */}
        <div className="absolute bottom-4 left-4 bg-white p-4 rounded-lg shadow-lg z-[1000]">
          <h4 className="font-medium text-gray-900 mb-2">Risk Levels</h4>
          <div className="space-y-1">
            {Object.entries(riskColors).map(([level, color]) => (
              <div key={level} className="flex items-center space-x-2">
                <div 
                  className="w-4 h-4 rounded-full border border-white shadow"
                  style={{ backgroundColor: color }}
                ></div>
                <span className="text-sm capitalize">{level} Risk</span>
              </div>
            ))}
          </div>
        </div>

        {/* Stats Panel */}
        <div className="absolute top-4 right-4 bg-white p-4 rounded-lg shadow-lg z-[1000] min-w-[200px]">
          <h4 className="font-medium text-gray-900 mb-3">Live Statistics</h4>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between">
              <span>Total Disasters:</span>
              <span className="font-medium">{filteredDisasters.length}</span>
            </div>
            <div className="flex justify-between">
              <span>High Risk:</span>
              <span className="font-medium text-red-600">
                {filteredDisasters.filter(d => (d.riskLevel || d.severity) === 'high').length}
              </span>
            </div>
            <div className="flex justify-between">
              <span>Medium Risk:</span>
              <span className="font-medium text-yellow-600">
                {filteredDisasters.filter(d => (d.riskLevel || d.severity) === 'medium').length}
              </span>
            </div>
            <div className="flex justify-between">
              <span>Affected Population:</span>
              <span className="font-medium">
                {filteredDisasters.reduce((sum, d) => sum + (d.affectedPopulation || d.affected_population || 0), 0).toLocaleString()}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default DisasterMap;
