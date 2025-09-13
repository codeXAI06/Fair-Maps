import React, { useEffect, useState, useRef } from 'react';
import { MapContainer, TileLayer, Marker, Popup, Circle, useMap } from 'react-leaflet';
import {
  MagnifyingGlassIcon,
  ExclamationTriangleIcon,
  UsersIcon,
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

// Custom icons for different disaster types
const disasterIcons = {
  earthquake: L.divIcon({
    html: '<div style="background-color: #DC2626; width: 20px; height: 20px; border-radius: 50%; border: 2px solid white; display: flex; align-items: center; justify-content: center; color: white; font-size: 12px;">🏢</div>',
    className: 'custom-div-icon',
    iconSize: [20, 20],
    iconAnchor: [10, 10]
  }),
  flood: L.divIcon({
    html: '<div style="background-color: #2563EB; width: 20px; height: 20px; border-radius: 50%; border: 2px solid white; display: flex; align-items: center; justify-content: center; color: white; font-size: 12px;">🌊</div>',
    className: 'custom-div-icon',
    iconSize: [20, 20],
    iconAnchor: [10, 10]
  }),
  hurricane: L.divIcon({
    html: '<div style="background-color: #7C3AED; width: 20px; height: 20px; border-radius: 50%; border: 2px solid white; display: flex; align-items: center; justify-content: center; color: white; font-size: 12px;">🌀</div>',
    className: 'custom-div-icon',
    iconSize: [20, 20],
    iconAnchor: [10, 10]
  }),
  thunderstorm: L.divIcon({
    html: '<div style="background-color: #F59E0B; width: 20px; height: 20px; border-radius: 50%; border: 2px solid white; display: flex; align-items: center; justify-content: center; color: white; font-size: 12px;">⚡</div>',
    className: 'custom-div-icon',
    iconSize: [20, 20],
    iconAnchor: [10, 10]
  }),
  wildfire: L.divIcon({
    html: '<div style="background-color: #EA580C; width: 20px; height: 20px; border-radius: 50%; border: 2px solid white; display: flex; align-items: center; justify-content: center; color: white; font-size: 12px;">🔥</div>',
    className: 'custom-div-icon',
    iconSize: [20, 20],
    iconAnchor: [10, 10]
  })
};

// Map control component for search functionality
function MapController({ searchLocation, onLocationFound }) {
  const map = useMap();
  
  useEffect(() => {
    if (searchLocation && searchLocation.trim()) {
      // Simple geocoding using OpenStreetMap Nominatim
      const geocodeLocation = async (location) => {
        try {
          const response = await fetch(
            `https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(location)}&limit=1`
          );
          const data = await response.json();
          if (data && data.length > 0) {
            const result = data[0];
            const lat = parseFloat(result.lat);
            const lng = parseFloat(result.lon);
            map.setView([lat, lng], 10);
            onLocationFound([lat, lng]);
          }
        } catch (error) {
          console.error('Geocoding error:', error);
        }
      };
      
      geocodeLocation(searchLocation);
    }
  }, [searchLocation, map, onLocationFound]);
  
  return null;
}

// Sample disaster data as fallback
const sampleDisasters = [
  {
    id: 1,
    type: 'Earthquake',
    coordinates: [35.6762, 139.6503], // Tokyo
    timestamp: '2024-01-15T10:30:00Z',
    riskLevel: 'high',
    affectedPopulation: 2500000,
    location: 'Tokyo, Japan'
  },
  {
    id: 2,
    type: 'Flood',
    coordinates: [23.6850, 90.3563], // Dhaka
    timestamp: '2024-01-15T08:15:00Z',
    riskLevel: 'medium',
    affectedPopulation: 1200000,
    location: 'Dhaka, Bangladesh'
  },
  {
    id: 3,
    type: 'Hurricane',
    coordinates: [25.7617, -80.1918], // Miami
    timestamp: '2024-01-15T12:00:00Z',
    riskLevel: 'high',
    affectedPopulation: 850000,
    location: 'Miami, USA'
  }
];

const riskColors = {
  high: '#EF4444',
  medium: '#F59E0B',
  low: '#10B981'
};

function DisasterMapSimple() {
  const [disasters, setDisasters] = useState(sampleDisasters);
  const [filters, setFilters] = useState({
    riskLevel: 'all',
    disasterType: 'all'
  });
  const [searchQuery, setSearchQuery] = useState('');
  const [searchLocation, setSearchLocation] = useState('');
  const [showPredictions, setShowPredictions] = useState(true);
  const [showPopulation, setShowPopulation] = useState(true);
  const [loading, setLoading] = useState(false);
  const [foundLocation, setFoundLocation] = useState(null);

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
      } finally {
        setLoading(false);
      }
    };

    fetchDisasters();
  }, []);

  const filteredDisasters = disasters.filter(disaster => {
    // Risk level filtering - check both riskLevel and severity fields
    const riskLevel = disaster.riskLevel || disaster.severity || 'medium';
    const matchesRisk = filters.riskLevel === 'all' || riskLevel === filters.riskLevel;
    
    // Disaster type filtering - check both type and disaster_type fields
    const disasterType = (disaster.type || disaster.disaster_type || '').toLowerCase();
    const matchesType = filters.disasterType === 'all' || disasterType === filters.disasterType;
    
    // Search filtering - search in location, description, and disaster type
    const searchText = searchQuery.toLowerCase();
    const matchesSearch = searchQuery === '' || 
                         (disaster.location || '').toLowerCase().includes(searchText) ||
                         (disaster.description || '').toLowerCase().includes(searchText) ||
                         disasterType.includes(searchText);
    
    return matchesRisk && matchesType && matchesSearch;
  });

  const handleLocationSearch = (e) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      setSearchLocation(searchQuery.trim());
    }
  };

  const getDisasterIcon = (disasterType) => {
    const type = disasterType.toLowerCase();
    return disasterIcons[type] || disasterIcons.earthquake;
  };

  const getPopulationColor = (population) => {
    if (population > 50000) return '#DC2626'; // Red for high population
    if (population > 10000) return '#F59E0B'; // Orange for medium population
    if (population > 1000) return '#10B981';  // Green for low population
    return '#6B7280'; // Gray for very low population
  };

  const getPopulationRadius = (population) => {
    if (population > 50000) return 25000;
    if (population > 10000) return 15000;
    if (population > 1000) return 8000;
    return 3000;
  };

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
              Real-time disaster monitoring {loading && "(Loading...)"}
            </p>
          </div>
          
          <div className="flex flex-col sm:flex-row space-y-2 sm:space-y-0 sm:space-x-4">
            <form onSubmit={handleLocationSearch} className="relative">
              <MagnifyingGlassIcon className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
              <input
                type="text"
                placeholder="Search locations..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-10 pr-4 py-2 border border-gray-300 rounded-lg"
              />
              <button type="submit" className="sr-only">Search</button>
            </form>

            <select
              value={filters.riskLevel}
              onChange={(e) => setFilters(prev => ({ ...prev, riskLevel: e.target.value }))}
              className="px-3 py-2 border border-gray-300 rounded-lg"
            >
              <option value="all">All Risk Levels</option>
              <option value="high">High Risk</option>
              <option value="medium">Medium Risk</option>
              <option value="low">Low Risk</option>
            </select>

            <select
              value={filters.disasterType}
              onChange={(e) => setFilters(prev => ({ ...prev, disasterType: e.target.value }))}
              className="px-3 py-2 border border-gray-300 rounded-lg"
            >
              <option value="all">All Types</option>
              <option value="earthquake">Earthquake</option>
              <option value="flood">Flood</option>
              <option value="hurricane">Hurricane</option>
              <option value="thunderstorm">Thunderstorm</option>
              <option value="wildfire">Wildfire</option>
            </select>

            <button
              onClick={() => setShowPredictions(!showPredictions)}
              className={`px-4 py-2 rounded-lg transition-colors ${
                showPredictions 
                  ? 'bg-blue-600 text-white' 
                  : 'bg-gray-200 text-gray-700'
              }`}
            >
              {showPredictions ? 'Hide' : 'Show'} Risk Areas
            </button>

            <button
              onClick={() => setShowPopulation(!showPopulation)}
              className={`px-4 py-2 rounded-lg transition-colors ${
                showPopulation 
                  ? 'bg-green-600 text-white' 
                  : 'bg-gray-200 text-gray-700'
              }`}
            >
              {showPopulation ? 'Hide' : 'Show'} Population
            </button>
          </div>
        </div>
      </div>

      {/* Map Container */}
      <div className="flex-1 relative" style={{ height: 'calc(100vh - 120px)', minHeight: '500px' }}>
        <MapContainer
          center={[20.0, 0.0]}
          zoom={2}
          style={{ height: '100%', width: '100%' }}
        >
          <TileLayer
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            attribution='&copy; OpenStreetMap contributors'
          />
          
          <MapController 
            searchLocation={searchLocation} 
            onLocationFound={setFoundLocation}
          />
          
          {/* Found location marker */}
          {foundLocation && (
            <Marker position={foundLocation}>
              <Popup>
                <div className="text-center">
                  <h3 className="font-bold">Search Result</h3>
                  <p>Location: {foundLocation[0].toFixed(4)}, {foundLocation[1].toFixed(4)}</p>
                </div>
              </Popup>
            </Marker>
          )}
          
          {filteredDisasters.map((disaster) => {
            let position;
            if (disaster.coordinates && Array.isArray(disaster.coordinates)) {
              position = disaster.coordinates;
            } else if (disaster.latitude !== undefined && disaster.longitude !== undefined) {
              position = [disaster.latitude, disaster.longitude];
            } else {
              return null;
            }
            
            const disasterType = disaster.type || disaster.disaster_type || 'Unknown';
            const riskLevel = disaster.riskLevel || disaster.severity || 'medium';
            const location = disaster.location || disaster.description || 'Unknown location';
            const affectedPop = disaster.affectedPopulation || disaster.affected_population || 0;
            
            if (!isValidCoordinate(position[0], position[1])) {
              return null;
            }
            
            return (
              <React.Fragment key={disaster.id}>
                <Marker 
                  position={position}
                  icon={getDisasterIcon(disasterType)}
                >
                  <Popup>
                    <div className="p-2">
                      <h3 className="font-bold text-lg capitalize flex items-center">
                        <ExclamationTriangleIcon className="h-5 w-5 mr-2 text-red-500" />
                        {disasterType}
                      </h3>
                      <div className="space-y-1 text-sm">
                        <div><strong>Location:</strong> {location}</div>
                        <div><strong>Risk Level:</strong> 
                          <span className={`ml-1 px-2 py-1 rounded text-xs ${
                            riskLevel === 'high' ? 'bg-red-100 text-red-800' :
                            riskLevel === 'medium' ? 'bg-yellow-100 text-yellow-800' :
                            'bg-green-100 text-green-800'
                          }`}>
                            {riskLevel.toUpperCase()}
                          </span>
                        </div>
                        <div className="flex items-center">
                          <UsersIcon className="h-4 w-4 mr-1" />
                          <strong>Population:</strong> {affectedPop.toLocaleString()}
                        </div>
                        <div><strong>Detected:</strong> {formatTimestamp(disaster.timestamp)}</div>
                        <div><strong>Source:</strong> {disaster.source || 'Unknown'}</div>
                      </div>
                    </div>
                  </Popup>
                </Marker>

                {/* Risk area circles */}
                {showPredictions && (
                  <Circle
                    center={position}
                    radius={riskLevel === 'high' ? 50000 : riskLevel === 'medium' ? 30000 : 15000}
                    pathOptions={{
                      color: getMarkerColor(riskLevel),
                      fillColor: getMarkerColor(riskLevel),
                      fillOpacity: 0.1,
                      weight: 2
                    }}
                  />
                )}

                {/* Population density circles */}
                {showPopulation && (
                  <Circle
                    center={position}
                    radius={getPopulationRadius(affectedPop)}
                    pathOptions={{
                      color: getPopulationColor(affectedPop),
                      fillColor: getPopulationColor(affectedPop),
                      fillOpacity: 0.05,
                      weight: 1,
                      dashArray: '5, 5'
                    }}
                  />
                )}
              </React.Fragment>
            );
          })}
        </MapContainer>

        {/* Enhanced Statistics Panel */}
        <div className="absolute bottom-4 left-4 bg-white p-4 rounded-lg shadow-lg z-[1000] min-w-[200px]">
          <h4 className="font-medium text-gray-900 mb-2">Live Statistics</h4>
          <div className="space-y-1 text-sm">
            <div className="flex justify-between">
              <span>Total Events:</span>
              <span className="font-bold">{filteredDisasters.length}</span>
            </div>
            <div className="flex justify-between text-red-600">
              <span>High Risk:</span>
              <span className="font-bold">{filteredDisasters.filter(d => (d.riskLevel || d.severity) === 'high').length}</span>
            </div>
            <div className="flex justify-between text-yellow-600">
              <span>Medium Risk:</span>
              <span className="font-bold">{filteredDisasters.filter(d => (d.riskLevel || d.severity) === 'medium').length}</span>
            </div>
            <div className="flex justify-between text-green-600">
              <span>Low Risk:</span>
              <span className="font-bold">{filteredDisasters.filter(d => (d.riskLevel || d.severity) === 'low').length}</span>
            </div>
            <hr className="my-2" />
            <div className="text-xs text-gray-500">
              Affected Population: {filteredDisasters.reduce((sum, d) => sum + (d.affectedPopulation || d.affected_population || 0), 0).toLocaleString()}
            </div>
          </div>
        </div>

        {/* Enhanced Legend */}
        <div className="absolute bottom-4 right-4 bg-white p-4 rounded-lg shadow-lg z-[1000]">
          <h4 className="font-medium text-gray-900 mb-2">Legend</h4>
          
          {/* Risk Levels */}
          <div className="mb-3">
            <h5 className="text-sm font-medium text-gray-700 mb-1">Risk Levels</h5>
            <div className="space-y-1">
              {Object.entries(riskColors).map(([level, color]) => (
                <div key={level} className="flex items-center space-x-2">
                  <div className="w-4 h-4 rounded-full" style={{ backgroundColor: color }}></div>
                  <span className="text-sm capitalize">{level} Risk</span>
                </div>
              ))}
            </div>
          </div>

          {/* Disaster Types */}
          <div className="mb-3">
            <h5 className="text-sm font-medium text-gray-700 mb-1">Disaster Types</h5>
            <div className="space-y-1 text-xs">
              <div className="flex items-center space-x-2">
                <span>🏢</span><span>Earthquake</span>
              </div>
              <div className="flex items-center space-x-2">
                <span>🌊</span><span>Flood</span>
              </div>
              <div className="flex items-center space-x-2">
                <span>🌀</span><span>Hurricane</span>
              </div>
              <div className="flex items-center space-x-2">
                <span>⚡</span><span>Thunderstorm</span>
              </div>
              <div className="flex items-center space-x-2">
                <span>🔥</span><span>Wildfire</span>
              </div>
            </div>
          </div>

          {/* Population Density */}
          {showPopulation && (
            <div>
              <h5 className="text-sm font-medium text-gray-700 mb-1">Population Density</h5>
              <div className="space-y-1 text-xs">
                <div className="flex items-center space-x-2">
                  <div className="w-3 h-3 rounded-full bg-red-600"></div>
                  <span>&gt;50K people</span>
                </div>
                <div className="flex items-center space-x-2">
                  <div className="w-3 h-3 rounded-full bg-yellow-600"></div>
                  <span>10K-50K people</span>
                </div>
                <div className="flex items-center space-x-2">
                  <div className="w-3 h-3 rounded-full bg-green-600"></div>
                  <span>1K-10K people</span>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default DisasterMapSimple;
