import React, { useState, useEffect, useRef } from 'react';
import { MapContainer, TileLayer, Marker, Popup, Circle, Polyline, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import 'leaflet.heat'; // Import the heatmap plugin
import { Target, Route, AlertTriangle, Brain, RefreshCw } from 'lucide-react';

// Fix for default markers
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: require('leaflet/dist/images/marker-icon-2x.png'),
  iconUrl: require('leaflet/dist/images/marker-icon.png'),
  shadowUrl: require('leaflet/dist/images/marker-shadow.png'),
});

// Custom HeatmapLayer component for React Leaflet
const HeatmapLayer = ({ points }) => {
  const map = useMap();
  const heatmapRef = useRef(null);

  useEffect(() => {
    if (!points || points.length === 0) return;

    // Remove existing heatmap layer
    if (heatmapRef.current) {
      map.removeLayer(heatmapRef.current);
    }

    // Convert points to heatmap format [lat, lng, intensity]
    const heatmapPoints = points
      .filter(point => point && point.latitude && point.longitude) // Filter out invalid points
      .map(point => {
        // Scale intensity based on risk level for better visibility
        let intensity = 0.3; // Base intensity
        if (point.risk_level === 'high') {
          intensity = 1.0;
        } else if (point.risk_level === 'medium') {
          intensity = 0.7;
        } else {
          intensity = 0.4;
        }
        
        return [
          point.latitude,
          point.longitude,
          intensity
        ];
    });

    // Create heatmap layer with enhanced visibility options
    heatmapRef.current = L.heatLayer(heatmapPoints, {
      radius: 40, // Larger radius for better coverage
      blur: 20, // More blur for smoother transitions
      maxZoom: 18, // Maximum zoom level
      max: 1.0, // Maximum intensity value
      minOpacity: 0.3, // Higher minimum opacity for better visibility
      gradient: {
        0.0: '#FFA500', // Orange for medium risk (since we filter out low)
        0.7: '#FF6500', // Red-orange transition
        1.0: '#FF0000'  // Red for high risk
      }
    });

    // Add to map
    map.addLayer(heatmapRef.current);

    // Cleanup function
    return () => {
      if (heatmapRef.current) {
        map.removeLayer(heatmapRef.current);
      }
    };
  }, [map, points]);

  return null; // This component doesn't render anything visible
};

// Custom icons for different risk levels
const createRiskIcon = (riskLevel) => {
  const color = riskLevel === 'high' ? '#ef4444' : 
               riskLevel === 'medium' ? '#f59e0b' : '#10b981';
  
  return L.divIcon({
    html: `<div style="background-color: ${color}; width: 20px; height: 20px; border-radius: 50%; border: 2px solid white; box-shadow: 0 1px 3px rgba(0,0,0,0.3);"></div>`,
    className: 'risk-marker',
    iconSize: [20, 20],
    iconAnchor: [10, 10]
  });
};

const MapUpdater = ({ center, zoom }) => {
  const map = useMap();
  
  useEffect(() => {
    if (center && zoom) {
      map.setView(center, zoom);
    }
  }, [map, center, zoom]);

  return null;
};

const MLPredictionMap = () => {
  const [disasters, setDisasters] = useState([]);
  const [riskGrid, setRiskGrid] = useState([]);
  const [evacuationRoutes, setEvacuationRoutes] = useState([]);
  const [predictions, setPredictions] = useState([]);
  const [selectedRiskLevel, setSelectedRiskLevel] = useState('all');
  const [showRiskGrid, setShowRiskGrid] = useState(false);
  const [showEvacuationRoutes, setShowEvacuationRoutes] = useState(true);
  const [loading, setLoading] = useState(false);
  const [mapCenter, setMapCenter] = useState([34.0522, -118.2437]);
  const [mapZoom, setMapZoom] = useState(10);
  const [indiaHeatmapData, setIndiaHeatmapData] = useState([]);
  const [showIndiaHeatmap, setShowIndiaHeatmap] = useState(false);
  const [useHeatmapView, setUseHeatmapView] = useState(true);
  const [indiaCities, setIndiaCities] = useState([]);
  const mapRef = useRef();

  useEffect(() => {
    fetchDisasters();
    generateRiskPredictions();
  }, []);

  const fetchDisasters = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/disasters');
      const data = await response.json();
      
      // Ensure data is an array before setting it
      if (Array.isArray(data)) {
        setDisasters(data);
      } else {
        console.warn('Disasters API did not return an array:', data);
        setDisasters([]); // Set to empty array as fallback
      }
    } catch (error) {
      console.error('Error fetching disasters:', error);
      setDisasters([]); // Set to empty array on error
    }
  };

  const generateRiskPredictions = async () => {
    setLoading(true);
    try {
      // Generate predictions for a grid around Los Angeles
      const locations = [];
      const latRange = [33.7, 34.4];
      const lonRange = [-118.7, -118.0];
      
      for (let lat = latRange[0]; lat <= latRange[1]; lat += 0.1) {
        for (let lon = lonRange[0]; lon <= lonRange[1]; lon += 0.1) {
          locations.push({ latitude: lat, longitude: lon });
        }
      }

      const response = await fetch('http://localhost:8000/api/predictions/disaster-risk', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          locations: locations,
          include_evacuation: true
        }),
      });
      
      const data = await response.json();
      setPredictions(data.predictions || []);
      setEvacuationRoutes(data.evacuation_routes || []);
    } catch (error) {
      console.error('Error generating predictions:', error);
    } finally {
      setLoading(false);
    }
  };

  const generateIndiaHeatmap = async () => {
    setLoading(true);
    try {
      const response = await fetch('http://localhost:8000/api/predictions/india-heatmap?resolution=20');
      const data = await response.json();
      
      if (data.heatmap_data) {
        setIndiaHeatmapData(data.heatmap_data);
        setIndiaCities(data.major_cities || []);
        setShowIndiaHeatmap(true);
        
        // Center map on India
        setMapCenter([20.5937, 78.9629]); // Center of India
        setMapZoom(5);
        
        console.log(`Loaded India heatmap with ${data.heatmap_data.length} total data points`);
        const mediumHighRiskPoints = data.heatmap_data.filter(point => point.risk_level !== 'low');
        console.log(`Displaying ${mediumHighRiskPoints.length} medium/high risk points (filtered out ${data.heatmap_data.length - mediumHighRiskPoints.length} low risk points)`);
        console.log('Risk summary:', data.risk_summary);
      }
    } catch (error) {
      console.error('Error generating India heatmap:', error);
      alert('Failed to generate India heatmap. Please make sure the ML model is trained.');
    } finally {
      setLoading(false);
    }
  };

  const generateRiskGridMap = async () => {
    setLoading(true);
    try {
      const bounds = {
        north: 34.4,
        south: 33.7,
        east: -118.0,
        west: -118.7
      };
      
      const response = await fetch(
        `http://localhost:8000/api/predictions/risk-map?north=${bounds.north}&south=${bounds.south}&east=${bounds.east}&west=${bounds.west}&resolution=15`
      );
      
      const data = await response.json();
      setRiskGrid(data.risk_grid || []);
      setShowRiskGrid(true);
    } catch (error) {
      console.error('Error generating risk grid:', error);
    } finally {
      setLoading(false);
    }
  };

  const filterPredictions = () => {
    if (selectedRiskLevel === 'all') return predictions;
    return predictions.filter(p => p.risk_level === selectedRiskLevel);
  };

  const getRiskColor = (riskLevel) => {
    switch (riskLevel) {
      case 'high': return '#ef4444';
      case 'medium': return '#f59e0b';
      case 'low': return '#10b981';
      default: return '#6b7280';
    }
  };

  const getRiskOpacity = (riskScore) => {
    return Math.max(0.2, Math.min(0.8, riskScore));
  };

  const StatCard = ({ title, value, color = 'blue', icon: Icon }) => (
    <div className={`bg-white p-4 rounded-lg shadow-md border-l-4 border-${color}-500`}>
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-gray-600">{title}</p>
          <p className="text-xl font-bold text-gray-900">{value}</p>
        </div>
        {Icon && <Icon className={`h-6 w-6 text-${color}-500`} />}
      </div>
    </div>
  );

  const filteredPredictions = filterPredictions();
  const highRiskCount = predictions.filter(p => p.risk_level === 'high').length;
  const mediumRiskCount = predictions.filter(p => p.risk_level === 'medium').length;
  const lowRiskCount = predictions.filter(p => p.risk_level === 'low').length;

  return (
    <div className="h-screen flex flex-col bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow-sm p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center">
            <Brain className="h-6 w-6 text-blue-600 mr-2" />
            <h1 className="text-xl font-bold text-gray-900">AI Disaster Prediction Map</h1>
          </div>
          <div className="flex space-x-2">
            <button
              onClick={generateRiskPredictions}
              disabled={loading}
              className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 disabled:opacity-50 flex items-center"
            >
              {loading ? <RefreshCw className="h-4 w-4 mr-2 animate-spin" /> : <Target className="h-4 w-4 mr-2" />}
              {loading ? 'Predicting...' : 'Generate Predictions'}
            </button>
            <button
              onClick={generateRiskGridMap}
              disabled={loading}
              className="bg-purple-600 text-white px-4 py-2 rounded-lg hover:bg-purple-700 disabled:opacity-50 flex items-center"
            >
              <AlertTriangle className="h-4 w-4 mr-2" />
              Risk Grid
            </button>
            <button
              onClick={generateIndiaHeatmap}
              disabled={loading}
              className="bg-orange-600 text-white px-4 py-2 rounded-lg hover:bg-orange-700 disabled:opacity-50 flex items-center"
            >
              <Brain className="h-4 w-4 mr-2" />
              India Heatmap
            </button>
          </div>
        </div>
      </div>

      {/* Stats and Controls */}
      <div className="bg-white p-4 border-b">
        <div className="grid grid-cols-1 md:grid-cols-5 gap-4 mb-4">
          <StatCard title="High Risk Areas" value={highRiskCount} color="red" icon={AlertTriangle} />
          <StatCard title="Medium Risk Areas" value={mediumRiskCount} color="yellow" />
          <StatCard title="Low Risk Areas" value={lowRiskCount} color="green" />
          <StatCard title="Evacuation Routes" value={evacuationRoutes.length} color="blue" icon={Route} />
          <StatCard title="Active Disasters" value={Array.isArray(disasters) ? disasters.length : 0} color="orange" />
        </div>

        <div className="flex flex-wrap items-center space-x-4">
          <div className="flex items-center space-x-2">
            <label className="text-sm font-medium text-gray-700">Risk Level:</label>
            <select
              value={selectedRiskLevel}
              onChange={(e) => setSelectedRiskLevel(e.target.value)}
              className="rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
            >
              <option value="all">All Levels</option>
              <option value="high">High Risk</option>
              <option value="medium">Medium Risk</option>
              <option value="low">Low Risk</option>
            </select>
          </div>

          <div className="flex items-center space-x-4">
            <label className="flex items-center">
              <input
                type="checkbox"
                checked={showRiskGrid}
                onChange={(e) => setShowRiskGrid(e.target.checked)}
                className="rounded border-gray-300 text-blue-600 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
              />
              <span className="ml-2 text-sm text-gray-700">Show Risk Grid</span>
            </label>

            <label className="flex items-center">
              <input
                type="checkbox"
                checked={showEvacuationRoutes}
                onChange={(e) => setShowEvacuationRoutes(e.target.checked)}
                className="rounded border-gray-300 text-blue-600 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
              />
              <span className="ml-2 text-sm text-gray-700">Show Evacuation Routes</span>
            </label>
            
            <label className="flex items-center">
              <input
                type="checkbox"
                checked={showIndiaHeatmap}
                onChange={(e) => setShowIndiaHeatmap(e.target.checked)}
                className="rounded border-gray-300 text-orange-600 shadow-sm focus:border-orange-300 focus:ring focus:ring-orange-200 focus:ring-opacity-50"
              />
              <span className="ml-2 text-sm text-gray-700">Show India Heatmap</span>
            </label>
            
            {showIndiaHeatmap && (
              <label className="flex items-center">
                <input
                  type="checkbox"
                  checked={useHeatmapView}
                  onChange={(e) => setUseHeatmapView(e.target.checked)}
                  className="rounded border-gray-300 text-red-600 shadow-sm focus:border-red-300 focus:ring focus:ring-red-200 focus:ring-opacity-50"
                />
                <span className="ml-2 text-sm text-gray-700">Use Heatmap View</span>
              </label>
            )}
          </div>
        </div>
      </div>

      {/* Map */}
      <div className="flex-1">
        <MapContainer
          center={mapCenter}
          zoom={mapZoom}
          style={{ height: '100%', width: '100%' }}
          ref={mapRef}
        >
          <MapUpdater center={mapCenter} zoom={mapZoom} />
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          {/* Existing Disasters */}
          {Array.isArray(disasters) && disasters.map((disaster) => (
            <Marker
              key={disaster.id}
              position={[disaster.latitude, disaster.longitude]}
              icon={createRiskIcon('high')}
            >
              <Popup>
                <div className="p-2">
                  <h3 className="font-bold text-lg">{disaster.title}</h3>
                  <p className="text-sm text-gray-600 mb-2">{disaster.disaster_type}</p>
                  <p className="text-xs text-gray-500">{disaster.description}</p>
                  <div className="mt-2 flex items-center">
                    <span className={`px-2 py-1 rounded-full text-xs ${
                      disaster.severity === 'high' ? 'bg-red-100 text-red-800' :
                      disaster.severity === 'medium' ? 'bg-yellow-100 text-yellow-800' :
                      'bg-green-100 text-green-800'
                    }`}>
                      {disaster.severity} severity
                    </span>
                  </div>
                </div>
              </Popup>
            </Marker>
          ))}

          {/* AI Risk Predictions */}
          {filteredPredictions.filter(prediction => prediction && prediction.location && prediction.location.latitude && prediction.location.longitude).map((prediction, index) => (
            <Marker
              key={`prediction-${index}`}
              position={[prediction.location.latitude, prediction.location.longitude]}
              icon={createRiskIcon(prediction.risk_level)}
            >
              <Popup>
                <div className="p-2">
                  <h3 className="font-bold text-lg">AI Risk Prediction</h3>
                  <div className="space-y-1 text-sm">
                    <div className="flex justify-between">
                      <span>Risk Level:</span>
                      <span className={`font-medium ${
                        prediction.risk_level === 'high' ? 'text-red-600' :
                        prediction.risk_level === 'medium' ? 'text-yellow-600' :
                        'text-green-600'
                      }`}>
                        {prediction.risk_level}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span>Risk Score:</span>
                      <span className="font-medium">{(prediction.risk_score * 100).toFixed(1)}%</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Disaster Probability:</span>
                      <span className="font-medium">{(prediction.disaster_probability * 100).toFixed(1)}%</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Predicted Type:</span>
                      <span className="font-medium">{prediction.predicted_disaster_type}</span>
                    </div>
                  </div>
                  <div className="mt-2 text-xs text-gray-500">
                    Powered by ML models
                  </div>
                </div>
              </Popup>
            </Marker>
          ))}

          {/* Risk Grid Visualization */}
          {showRiskGrid && riskGrid.filter(gridPoint => gridPoint && gridPoint.latitude && gridPoint.longitude).map((gridPoint, index) => (
            <Circle
              key={`grid-${index}`}
              center={[gridPoint.latitude, gridPoint.longitude]}
              radius={500}
              fillColor={getRiskColor(gridPoint.risk_level)}
              fillOpacity={getRiskOpacity(gridPoint.risk_score)}
              color={getRiskColor(gridPoint.risk_level)}
              weight={1}
              opacity={0.8}
            >
              <Popup>
                <div className="p-2">
                  <h4 className="font-bold">Grid Risk Analysis</h4>
                  <div className="text-sm space-y-1">
                    <div>Risk: {(gridPoint.risk_score * 100).toFixed(1)}%</div>
                    <div>Level: {gridPoint.risk_level}</div>
                    <div>Type: {gridPoint.predicted_disaster_type}</div>
                  </div>
                </div>
              </Popup>
            </Circle>
          ))}

          {/* India Heatmap Visualization */}
          {showIndiaHeatmap && useHeatmapView && <HeatmapLayer points={indiaHeatmapData.filter(point => point.risk_level !== 'low')} />}
          
          {/* India Points Visualization (alternative to heatmap) */}
          {showIndiaHeatmap && !useHeatmapView && indiaHeatmapData
            .filter(point => point && point.latitude && point.longitude && point.risk_level !== 'low') // Only show medium and high risk points with valid coordinates
            .map((point, index) => (
            <Circle
              key={`india-point-${index}`}
              center={[point.latitude, point.longitude]}
              radius={5000} // Even smaller radius for better visibility
              fillColor={point.color}
              fillOpacity={0.8}
              color={point.color}
              weight={1}
              opacity={0.9}
            >
              <Popup>
                <div className="p-2">
                  <h4 className="font-bold text-orange-600">India Risk Point</h4>
                  <div className="text-sm space-y-1">
                    <div className="flex justify-between">
                      <span>Location:</span>
                      <span className="font-medium">{point.latitude.toFixed(2)}, {point.longitude.toFixed(2)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Risk Level:</span>
                      <span className={`font-medium ${
                        point.risk_level === 'high' ? 'text-red-600' :
                        point.risk_level === 'medium' ? 'text-orange-600' :
                        'text-yellow-600'
                      }`}>
                        {point.risk_level}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span>Risk Score:</span>
                      <span className="font-medium">{(point.risk_score * 100).toFixed(1)}%</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Disaster Type:</span>
                      <span className="font-medium">{point.predicted_disaster_type}</span>
                    </div>
                  </div>
                  <div className="mt-2 text-xs text-gray-500">
                    AI-powered India-wide analysis
                  </div>
                </div>
              </Popup>
            </Circle>
          ))}

          {/* India Major Cities */}
          {showIndiaHeatmap && indiaCities.filter(city => city && city.latitude && city.longitude).map((city, index) => (
            <Marker
              key={`india-city-${index}`}
              position={[city.latitude, city.longitude]}
              icon={createRiskIcon(city.risk_level)}
            >
              <Popup>
                <div className="p-2">
                  <h3 className="font-bold text-lg text-orange-600">{city.city_name}</h3>
                  <div className="space-y-1 text-sm">
                    <div className="flex justify-between">
                      <span>Risk Level:</span>
                      <span className={`font-medium ${
                        city.risk_level === 'high' ? 'text-red-600' :
                        city.risk_level === 'medium' ? 'text-orange-600' :
                        'text-yellow-600'
                      }`}>
                        {city.risk_level}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span>Risk Score:</span>
                      <span className="font-medium">{(city.risk_score * 100).toFixed(1)}%</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Predicted Type:</span>
                      <span className="font-medium">{city.predicted_disaster_type}</span>
                    </div>
                  </div>
                  <div className="mt-2 text-xs text-gray-500">
                    Major Indian city analysis
                  </div>
                </div>
              </Popup>
            </Marker>
          ))}

          {/* Evacuation Routes */}
          {showEvacuationRoutes && evacuationRoutes.map((route, index) => (
            <Polyline
              key={`route-${index}`}
              positions={route.route_points || [
                [route.start_location?.latitude || 34.0, route.start_location?.longitude || -118.3],
                [route.end_location?.latitude || 34.1, route.end_location?.longitude || -118.2]
              ]}
              color="#2563eb"
              weight={4}
              opacity={0.7}
            >
              <Popup>
                <div className="p-2">
                  <h4 className="font-bold">Evacuation Route</h4>
                  <div className="text-sm space-y-1">
                    <div>Route ID: {route.id || index + 1}</div>
                    <div>Estimated Time: {route.estimated_time || '15-30 min'}</div>
                    <div>Capacity: {route.capacity || 'High'}</div>
                    <div>Status: {route.status || 'Open'}</div>
                  </div>
                  <div className="mt-2 text-xs text-gray-500">
                    AI-optimized evacuation path
                  </div>
                </div>
              </Popup>
            </Polyline>
          ))}
        </MapContainer>
      </div>

      {/* Legend */}
      <div className="bg-white p-4 border-t">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-6">
            <div className="flex items-center space-x-2">
              <div className="w-4 h-4 bg-red-500 rounded-full"></div>
              <span className="text-sm text-gray-700">High Risk</span>
            </div>
            <div className="flex items-center space-x-2">
              <div className="w-4 h-4 bg-yellow-500 rounded-full"></div>
              <span className="text-sm text-gray-700">Medium Risk</span>
            </div>
            <div className="flex items-center space-x-2">
              <div className="w-4 h-4 bg-green-500 rounded-full"></div>
              <span className="text-sm text-gray-700">Low Risk</span>
            </div>
            <div className="flex items-center space-x-2">
              <div className="w-4 h-1 bg-blue-600"></div>
              <span className="text-sm text-gray-700">Evacuation Route</span>
            </div>
          </div>
          <div className="text-sm text-gray-500">
            Predictions powered by ML models • Updated in real-time
          </div>
        </div>
      </div>
    </div>
  );
};

export default MLPredictionMap;
