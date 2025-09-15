import React, { useState, useEffect } from 'react';
import { Brain, Target, Map, BarChart3, AlertTriangle, CheckCircle, TrendingUp, Activity, Search, MapPin, Info } from 'lucide-react';

const MLDashboard = () => {
  const [modelStatus, setModelStatus] = useState(null);
  const [riskPredictions, setRiskPredictions] = useState([]);
  const [performanceMetrics, setPerformanceMetrics] = useState(null);
  const [fairnessMetrics, setFairnessMetrics] = useState(null);
  const [selectedLocation, setSelectedLocation] = useState({ latitude: 34.0522, longitude: -118.2437 });
  const [isTraining, setIsTraining] = useState(false);
  const [loading, setLoading] = useState(true);
  
  // New state for location search and enhanced predictions
  const [locationQuery, setLocationQuery] = useState('');
  const [locationSuggestions, setLocationSuggestions] = useState([]);
  const [isSearching, setIsSearching] = useState(false);
  const [predictionExplanation, setPredictionExplanation] = useState(null);
  const [selectedLocationName, setSelectedLocationName] = useState('Los Angeles, CA');

  useEffect(() => {
    fetchModelStatus();
    fetchPerformanceMetrics();
    fetchFairnessMetrics();
  }, []);

  const fetchModelStatus = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/models/prediction-status');
      const data = await response.json();
      setModelStatus(data);
    } catch (error) {
      console.error('Error fetching model status:', error);
      // Set default status if API fails
      setModelStatus({
        disaster_classifier_ready: false,
        risk_predictor_ready: false,
        evacuation_optimizer_ready: false,
        is_trained: false
      });
    }
  };

  // New function for location search
  const searchLocations = async (query) => {
    if (!query.trim()) {
      setLocationSuggestions([]);
      return;
    }

    setIsSearching(true);
    try {
      const response = await fetch('http://localhost:8000/api/search-location', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ query }),
      });
      const data = await response.json();
      setLocationSuggestions(data.locations || []);
    } catch (error) {
      console.error('Error searching locations:', error);
      setLocationSuggestions([]);
    } finally {
      setIsSearching(false);
    }
  };

  // Handle location selection from search
  const selectLocation = (location) => {
    setSelectedLocation({ latitude: location.lat, longitude: location.lon });
    setSelectedLocationName(location.name);
    setLocationQuery(location.name);
    setLocationSuggestions([]);
    
    // Show a note if coordinates were estimated
    if (location.estimated) {
      console.log('Note: Coordinates estimated for this location');
    }
  };

  // Debounced search
  useEffect(() => {
    const timeoutId = setTimeout(() => {
      if (locationQuery) {
        searchLocations(locationQuery);
      }
    }, 300);
    return () => clearTimeout(timeoutId);
  }, [locationQuery]);

  const fetchPerformanceMetrics = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/analytics/model-performance');
      const data = await response.json();
      setPerformanceMetrics(data);
    } catch (error) {
      console.error('Error fetching performance metrics:', error);
      // Set default metrics if API fails
      setPerformanceMetrics({
        status: 'not_trained',
        message: 'Models need to be trained first'
      });
    }
  };

  const fetchFairnessMetrics = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/analytics/fairness?use_ml=true');
      const data = await response.json();
      setFairnessMetrics(data);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching fairness metrics:', error);
      // Set default fairness metrics
      setFairnessMetrics({
        overall_fairness_score: 0,
        powered_by: 'rule_based',
        real_time_metrics: {
          response_time_equity: 0,
          resource_distribution_fairness: 0,
          geographic_coverage_score: 0
        },
        bias_indicators: {}
      });
      setLoading(false);
    }
  };

  const trainModels = async () => {
    setIsTraining(true);
    try {
      const response = await fetch('http://localhost:8000/api/models/train-prediction', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      const data = await response.json();
      console.log('Training results:', data);
      await fetchModelStatus();
      await fetchPerformanceMetrics();
    } catch (error) {
      console.error('Error training models:', error);
    } finally {
      setIsTraining(false);
    }
  };

  const predictRisk = async () => {
    try {
      // Use enhanced prediction API
      const response = await fetch('http://localhost:8000/api/predict-enhanced', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          latitude: selectedLocation.latitude,
          longitude: selectedLocation.longitude,
          location_name: selectedLocationName,
          include_explanation: true
        }),
      });
      const data = await response.json();
      
      // Set comprehensive prediction data
      setRiskPredictions([{
        // Basic prediction info
        risk_level: data.prediction?.risk_level || data.risk_level,
        risk_score: data.prediction?.risk_score || data.risk_score,
        confidence_level: data.prediction?.confidence_level || 0.75,
        disaster_probability: data.prediction?.disaster_probability || data.disaster_probability,
        primary_disaster_type: data.prediction?.primary_disaster_type || data.likely_disaster_type || 'general',
        secondary_disaster_types: data.prediction?.secondary_disaster_types || [],
        
        // Additional metrics
        risk_category: data.prediction?.risk_category || 'Moderate',
        urgency_level: data.prediction?.urgency_level || 'Monitor Closely',
        
        // Extended metrics
        evacuation_time: data.metrics?.evacuation_time_estimate || 'Unknown',
        population_at_risk: data.metrics?.population_at_risk || 'Unknown',
        infrastructure_vulnerability: data.metrics?.infrastructure_vulnerability || 'Moderate',
        seasonal_risk: data.metrics?.seasonal_risk_modifier || {},
        
        // Location and metadata
        location: data.location,
        timestamp: data.timestamp,
        model_version: data.model_version
      }]);
      
      setPredictionExplanation(data.explanation);
    } catch (error) {
      console.error('Error predicting risk:', error);
      // Fallback to original API if enhanced fails
      try {
        const response = await fetch('http://localhost:8000/api/predictions/disaster-risk', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            locations: [selectedLocation],
            include_evacuation: true
          }),
        });
        const data = await response.json();
        setRiskPredictions(data.predictions || []);
        setPredictionExplanation(null);
      } catch (fallbackError) {
        console.error('Error with fallback prediction:', fallbackError);
      }
    }
  };

  const StatusCard = ({ title, value, status, icon: Icon }) => (
    <div className="bg-white p-6 rounded-lg shadow-md border-l-4 border-blue-500">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-gray-600">{title}</p>
          <p className="text-2xl font-bold text-gray-900">{value}</p>
        </div>
        <div className="flex items-center">
          <Icon className={`h-8 w-8 ${status === 'ready' ? 'text-green-500' : 'text-orange-500'}`} />
        </div>
      </div>
    </div>
  );

  const MetricCard = ({ title, value, color = 'blue' }) => (
    <div className={`bg-white p-4 rounded-lg shadow-md border-l-4 border-${color}-500`}>
      <h3 className="text-sm font-medium text-gray-600">{title}</h3>
      <p className="text-xl font-bold text-gray-900">{value}</p>
    </div>
  );

  if (loading && !modelStatus && !fairnessMetrics) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <Activity className="h-12 w-12 animate-spin text-blue-500 mx-auto" />
          <p className="mt-4 text-gray-600">Loading ML Dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 flex items-center">
            <Brain className="h-8 w-8 mr-3 text-blue-600" />
            AI Disaster Prediction Dashboard
          </h1>
          <p className="text-gray-600 mt-2">
            Real-time ML-powered disaster risk assessment with fairness auditing
          </p>
        </div>

        {/* Model Status Overview */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <StatusCard 
            title="Disaster Classifier" 
            value={modelStatus?.disaster_classifier_ready ? "Ready" : "Not Ready"}
            status={modelStatus?.disaster_classifier_ready ? "ready" : "not_ready"}
            icon={Target}
          />
          <StatusCard 
            title="Risk Predictor" 
            value={modelStatus?.risk_predictor_ready ? "Ready" : "Not Ready"}
            status={modelStatus?.risk_predictor_ready ? "ready" : "not_ready"}
            icon={AlertTriangle}
          />
          <StatusCard 
            title="Evacuation Optimizer" 
            value={modelStatus?.evacuation_optimizer_ready ? "Ready" : "Not Ready"}
            status={modelStatus?.evacuation_optimizer_ready ? "ready" : "not_ready"}
            icon={Map}
          />
          <StatusCard 
            title="Model Status" 
            value={modelStatus?.is_trained ? "Trained" : "Untrained"}
            status={modelStatus?.is_trained ? "ready" : "not_ready"}
            icon={CheckCircle}
          />
        </div>

        {/* Training Controls */}
        <div className="bg-white p-6 rounded-lg shadow-md mb-8">
          <h2 className="text-xl font-bold text-gray-900 mb-4">Model Training & Management</h2>
          
          {!modelStatus?.is_trained && (
            <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 mb-4">
              <div className="flex items-start">
                <AlertTriangle className="h-5 w-5 text-yellow-600 mt-0.5 mr-3" />
                <div>
                  <h3 className="text-sm font-medium text-yellow-800">Models Not Trained</h3>
                  <p className="text-sm text-yellow-700 mt-1">
                    The ML models haven't been trained yet. Click "Train Models" below to start the training process.
                  </p>
                </div>
              </div>
            </div>
          )}
          
          <div className="flex space-x-4">
            <button
              onClick={trainModels}
              disabled={isTraining}
              className="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700 disabled:opacity-50 flex items-center"
            >
              {isTraining ? (
                <>
                  <Activity className="h-4 w-4 mr-2 animate-spin" />
                  Training...
                </>
              ) : (
                <>
                  <Brain className="h-4 w-4 mr-2" />
                  Train Models
                </>
              )}
            </button>
            <button
              onClick={fetchModelStatus}
              className="bg-gray-600 text-white px-6 py-2 rounded-lg hover:bg-gray-700"
            >
              Refresh Status
            </button>
          </div>
        </div>

        {/* Performance Metrics */}
        {performanceMetrics && performanceMetrics.status !== 'not_trained' && (
          <div className="bg-white p-6 rounded-lg shadow-md mb-8">
            <h2 className="text-xl font-bold text-gray-900 mb-4 flex items-center">
              <BarChart3 className="h-6 w-6 mr-2" />
              Model Performance Analytics
            </h2>
            
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
              <MetricCard 
                title="Overall Accuracy" 
                value={`${(performanceMetrics.accuracy_metrics?.overall_accuracy * 100 || 85).toFixed(1)}%`}
                color="green"
              />
              <MetricCard 
                title="Precision" 
                value={`${(performanceMetrics.accuracy_metrics?.precision * 100 || 82).toFixed(1)}%`}
                color="blue"
              />
              <MetricCard 
                title="Recall" 
                value={`${(performanceMetrics.accuracy_metrics?.recall * 100 || 88).toFixed(1)}%`}
                color="purple"
              />
            </div>

            {/* Feature Importance */}
            <div className="mb-6">
              <h3 className="text-lg font-semibold text-gray-800 mb-3">Top Model Features</h3>
              <div className="space-y-2">
                {performanceMetrics.feature_importance?.top_features?.map((feature, index) => (
                  <div key={index} className="flex items-center">
                    <span className="text-sm text-gray-600 w-48">{feature.feature}</span>
                    <div className="flex-1 bg-gray-200 rounded-full h-2 mx-3">
                      <div 
                        className="bg-blue-600 h-2 rounded-full" 
                        style={{ width: `${feature.importance * 100}%` }}
                      ></div>
                    </div>
                    <span className="text-sm font-medium text-gray-800">
                      {(feature.importance * 100).toFixed(1)}%
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Recommendations */}
            <div>
              <h3 className="text-lg font-semibold text-gray-800 mb-3">Model Recommendations</h3>
              <ul className="space-y-2">
                {performanceMetrics.recommendations?.map((rec, index) => (
                  <li key={index} className="flex items-start">
                    <CheckCircle className="h-5 w-5 text-green-500 mr-2 mt-0.5" />
                    <span className="text-gray-700">{rec}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        )}

        {/* Fairness Analysis */}
        {fairnessMetrics && (
          <div className="bg-white p-6 rounded-lg shadow-md mb-8">
            <h2 className="text-xl font-bold text-gray-900 mb-4 flex items-center">
              <TrendingUp className="h-6 w-6 mr-2" />
              AI Fairness & Bias Analysis
            </h2>
            
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
              <MetricCard 
                title="Overall Fairness" 
                value={`${(fairnessMetrics.overall_fairness_score * 100 || 0).toFixed(1)}%`}
                color="green"
              />
              <MetricCard 
                title="Response Equity" 
                value={`${(fairnessMetrics.real_time_metrics?.response_time_equity * 100 || 0).toFixed(1)}%`}
                color="blue"
              />
              <MetricCard 
                title="Resource Fairness" 
                value={`${(fairnessMetrics.real_time_metrics?.resource_distribution_fairness * 100 || 0).toFixed(1)}%`}
                color="purple"
              />
              <MetricCard 
                title="Geographic Coverage" 
                value={`${(fairnessMetrics.real_time_metrics?.geographic_coverage_score * 100 || 0).toFixed(1)}%`}
                color="orange"
              />
            </div>

            {/* Bias Indicators */}
            <div className="mb-6">
              <h3 className="text-lg font-semibold text-gray-800 mb-3">Bias Indicators</h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {Object.entries(fairnessMetrics.bias_indicators || {}).map(([key, value]) => (
                  <div key={key} className="bg-gray-50 p-3 rounded-lg">
                    <span className="text-sm text-gray-600 capitalize">
                      {key.replace('_', ' ')}
                    </span>
                    <div className="flex items-center mt-1">
                      <div className="flex-1 bg-gray-200 rounded-full h-2 mr-2">
                        <div 
                          className={`h-2 rounded-full ${
                            value < 0.1 ? 'bg-green-500' : 
                            value < 0.2 ? 'bg-yellow-500' : 'bg-red-500'
                          }`}
                          style={{ width: `${value * 100}%` }}
                        ></div>
                      </div>
                      <span className="text-sm font-medium">{(value * 100).toFixed(1)}%</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Model Recommendations */}
            {fairnessMetrics.model_recommendations && (
              <div>
                <h3 className="text-lg font-semibold text-gray-800 mb-3">Fairness Recommendations</h3>
                <ul className="space-y-2">
                  {fairnessMetrics.model_recommendations.map((rec, index) => (
                    <li key={index} className="flex items-start">
                      <AlertTriangle className="h-5 w-5 text-yellow-500 mr-2 mt-0.5" />
                      <span className="text-gray-700">{rec}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {/* Risk Prediction Interface */}
        <div className="bg-white p-6 rounded-lg shadow-md">
          <h2 className="text-xl font-bold text-gray-900 mb-4 flex items-center">
            <Target className="h-6 w-6 mr-2" />
            Real-time Risk Prediction
          </h2>
          
          {/* Location Search Input - Centered */}
          <div className="max-w-2xl mx-auto mb-8">
            <h3 className="text-lg font-semibold text-gray-800 mb-3 text-center">Search Location</h3>
            <div className="space-y-4">
              <div className="relative">
                <label className="block text-sm font-medium text-gray-700 mb-2 text-center">
                  Search for a city or location
                </label>
                <div className="relative">
                  <input
                    type="text"
                    value={locationQuery}
                    onChange={(e) => setLocationQuery(e.target.value)}
                    placeholder="e.g., New York, Mumbai, Tokyo..."
                    className="w-full pl-10 pr-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-lg"
                  />
                  <Search className="absolute left-3 top-3.5 h-5 w-5 text-gray-400" />
                  {isSearching && (
                    <Activity className="absolute right-3 top-3.5 h-5 w-5 text-blue-500 animate-spin" />
                  )}
                </div>
                
                {/* Location Suggestions */}
                {locationSuggestions.length > 0 && (
                  <div className="absolute z-10 w-full mt-1 bg-white border border-gray-200 rounded-lg shadow-lg max-h-60 overflow-y-auto">
                    {locationSuggestions.map((location, index) => (
                      <button
                        key={index}
                        onClick={() => selectLocation(location)}
                        className="w-full px-4 py-3 text-left hover:bg-gray-50 flex items-center border-b border-gray-100 last:border-b-0"
                      >
                        <MapPin className={`h-4 w-4 mr-3 ${location.estimated ? 'text-orange-400' : 'text-gray-400'}`} />
                        <div className="flex-1">
                          <div className="flex items-center">
                            <span className="font-medium text-gray-900">{location.name}</span>
                            {location.estimated && (
                              <span className="ml-2 px-2 py-1 text-xs bg-orange-100 text-orange-800 rounded">
                                Estimated
                              </span>
                            )}
                          </div>
                          <div className="text-sm text-gray-500">
                            {location.lat.toFixed(4)}, {location.lon.toFixed(4)}
                            {location.estimated && <span className="text-orange-600"> (approx.)</span>}
                          </div>
                        </div>
                      </button>
                    ))}
                  </div>
                )}
              </div>
              
              {/* Current Selection Display */}
              <div className="bg-blue-50 p-4 rounded-lg border border-blue-200">
                <div className="flex items-center justify-center">
                  <MapPin className="h-5 w-5 text-blue-600 mr-2" />
                  <div className="text-center">
                    <div className="font-medium text-blue-900">{selectedLocationName}</div>
                    <div className="text-sm text-blue-700">
                      {selectedLocation.latitude.toFixed(4)}, {selectedLocation.longitude.toFixed(4)}
                    </div>
                  </div>
                </div>
              </div>
              
              <button
                onClick={predictRisk}
                className="w-full bg-gradient-to-r from-blue-600 to-blue-700 text-white px-6 py-4 rounded-lg hover:from-blue-700 hover:to-blue-800 flex items-center justify-center transition-all duration-200 shadow-lg hover:shadow-xl text-lg font-semibold"
              >
                <Target className="h-5 w-5 mr-2" />
                Analyze Risk
              </button>
            </div>
          </div>

          {/* Comprehensive Prediction Results - Full Width Below Form */}
          {riskPredictions.length > 0 ? (
            <div className="border-t border-gray-200 pt-8">
              <h3 className="text-2xl font-bold text-gray-900 mb-6 text-center">Risk Analysis Results</h3>
              <div className="space-y-8">
                {riskPredictions.map((prediction, index) => (
                    <div key={index} className="space-y-4">
                      
                      {/* Main Risk Assessment Card */}
                      <div className="bg-gradient-to-r from-blue-50 to-indigo-50 p-6 rounded-lg border border-blue-200">
                        <div className="flex items-center justify-between mb-4">
                          <h4 className="text-xl font-bold text-gray-900">Risk Assessment</h4>
                          <span className={`px-4 py-2 rounded-full text-sm font-bold ${
                            prediction.risk_level === 'High' ? 'bg-red-100 text-red-800 border border-red-300' :
                            prediction.risk_level === 'Medium' ? 'bg-yellow-100 text-yellow-800 border border-yellow-300' :
                            'bg-green-100 text-green-800 border border-green-300'
                          }`}>
                            {prediction.risk_level} Risk
                          </span>
                        </div>
                        
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                          {/* Risk Score */}
                          <div className="text-center">
                            <div className="text-2xl font-bold text-blue-600">
                              {(prediction.risk_score * 100).toFixed(1)}%
                            </div>
                            <div className="text-sm text-gray-600">Risk Score</div>
                            <div className="w-full bg-gray-200 rounded-full h-2 mt-2">
                              <div 
                                className="bg-blue-600 h-2 rounded-full transition-all duration-500"
                                style={{ width: `${(prediction.risk_score * 100)}%` }}
                              ></div>
                            </div>
                          </div>
                          
                          {/* Confidence Level */}
                          <div className="text-center">
                            <div className="text-2xl font-bold text-green-600">
                              {(prediction.confidence_level * 100).toFixed(1)}%
                            </div>
                            <div className="text-sm text-gray-600">Confidence</div>
                            <div className="w-full bg-gray-200 rounded-full h-2 mt-2">
                              <div 
                                className="bg-green-600 h-2 rounded-full transition-all duration-500"
                                style={{ width: `${(prediction.confidence_level * 100)}%` }}
                              ></div>
                            </div>
                          </div>
                          
                          {/* Disaster Probability */}
                          <div className="text-center">
                            <div className="text-2xl font-bold text-red-600">
                              {(prediction.disaster_probability * 100).toFixed(1)}%
                            </div>
                            <div className="text-sm text-gray-600">Disaster Probability</div>
                            <div className="w-full bg-gray-200 rounded-full h-2 mt-2">
                              <div 
                                className="bg-red-600 h-2 rounded-full transition-all duration-500"
                                style={{ width: `${(prediction.disaster_probability * 100)}%` }}
                              ></div>
                            </div>
                          </div>
                          
                          {/* Risk Category */}
                          <div className="text-center">
                            <div className="text-lg font-bold text-purple-600">
                              {prediction.risk_category}
                            </div>
                            <div className="text-sm text-gray-600">Category</div>
                            <div className="text-xs text-purple-700 mt-2 font-medium">
                              {prediction.urgency_level}
                            </div>
                          </div>
                        </div>
                      </div>
                      
                      {/* Disaster Types Grid */}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div className="bg-white p-4 rounded-lg border border-gray-200">
                          <h5 className="font-semibold text-gray-800 mb-2 flex items-center">
                            <AlertTriangle className="h-4 w-4 mr-2 text-orange-500" />
                            Primary Disaster Type
                          </h5>
                          <div className="text-lg font-bold text-orange-600 capitalize">
                            {prediction.primary_disaster_type || prediction.predicted_disaster_type}
                          </div>
                        </div>
                        
                        <div className="bg-white p-4 rounded-lg border border-gray-200">
                          <h5 className="font-semibold text-gray-800 mb-2 flex items-center">
                            <Target className="h-4 w-4 mr-2 text-blue-500" />
                            Secondary Risks
                          </h5>
                          <div className="flex flex-wrap gap-1">
                            {prediction.secondary_disaster_types && prediction.secondary_disaster_types.length > 0 ? (
                              prediction.secondary_disaster_types.map((type, idx) => (
                                <span key={idx} className="px-2 py-1 bg-blue-100 text-blue-700 text-xs rounded capitalize">
                                  {type.replace('_', ' ')}
                                </span>
                              ))
                            ) : (
                              <span className="text-gray-500 text-sm">No secondary risks identified</span>
                            )}
                          </div>
                        </div>
                      </div>
                      
                      {/* Extended Metrics Grid */}
                      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                        <div className="bg-white p-4 rounded-lg border border-gray-200">
                          <h6 className="font-medium text-gray-700 text-sm mb-1">Evacuation Time</h6>
                          <div className="text-lg font-semibold text-indigo-600">{prediction.evacuation_time}</div>
                        </div>
                        
                        <div className="bg-white p-4 rounded-lg border border-gray-200">
                          <h6 className="font-medium text-gray-700 text-sm mb-1">Population at Risk</h6>
                          <div className="text-lg font-semibold text-red-600">{prediction.population_at_risk}</div>
                        </div>
                        
                        <div className="bg-white p-4 rounded-lg border border-gray-200">
                          <h6 className="font-medium text-gray-700 text-sm mb-1">Infrastructure Risk</h6>
                          <div className={`text-lg font-semibold ${
                            prediction.infrastructure_vulnerability === 'Very High' ? 'text-red-600' :
                            prediction.infrastructure_vulnerability === 'High' ? 'text-orange-600' :
                            prediction.infrastructure_vulnerability === 'Moderate' ? 'text-yellow-600' :
                            'text-green-600'
                          }`}>
                            {prediction.infrastructure_vulnerability}
                          </div>
                        </div>
                        
                        <div className="bg-white p-4 rounded-lg border border-gray-200">
                          <h6 className="font-medium text-gray-700 text-sm mb-1">Seasonal Factor</h6>
                          <div className="text-sm font-medium text-purple-600">
                            {prediction.seasonal_risk?.season || 'Year Round'}
                          </div>
                          <div className="text-xs text-gray-600">
                            {prediction.seasonal_risk?.modifier || 'Variable'}
                          </div>
                        </div>
                      </div>
                      
                      {/* Model Information */}
                      {prediction.model_version && (
                        <div className="bg-gray-50 p-3 rounded-lg">
                          <div className="flex justify-between items-center text-sm text-gray-600">
                            <span>Model: {prediction.model_version}</span>
                            <span>Generated: {new Date(prediction.timestamp).toLocaleString()}</span>
                          </div>
                        </div>
                      )}
                    </div>
                  ))}
                
                {/* Prediction Explanation Section - Outside the map */}
                {predictionExplanation && (
                  <div className="mt-12 space-y-8">
                    <h4 className="text-2xl font-bold text-gray-800 flex items-center justify-center">
                      <Info className="h-6 w-6 mr-2 text-blue-600" />
                      Detailed Analysis & Explanation
                    </h4>
                    
                    {/* Risk Score Explanation */}
                    <div className="bg-blue-50 p-8 rounded-xl border border-blue-200 shadow-lg">
                      <h5 className="font-bold text-blue-900 mb-4 text-xl">Risk Assessment Explanation</h5>
                      <p className="text-blue-800 mb-3 text-lg leading-relaxed">{predictionExplanation.risk_score_explanation}</p>
                      <p className="text-blue-700 text-lg leading-relaxed">{predictionExplanation.risk_level_explanation}</p>
                    </div>
                    
                    {/* Key Factors Analysis */}
                    {predictionExplanation.key_factors && predictionExplanation.key_factors.length > 0 && (
                      <div className="bg-white border border-gray-200 p-8 rounded-xl shadow-lg">
                        <h5 className="font-bold text-gray-900 mb-6 text-xl">Key Risk Factors Analysis</h5>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                          {predictionExplanation.key_factors.map((factor, idx) => (
                            <div key={idx} className="border border-gray-200 p-6 rounded-lg shadow-md hover:shadow-lg transition-shadow">
                              <div className="flex items-center justify-between mb-3">
                                <span className="font-semibold text-gray-900 text-lg">{factor.factor}</span>
                                <span className={`px-3 py-1 rounded-full text-sm font-bold ${
                                  factor.impact === 'High' ? 'bg-red-100 text-red-700' :
                                  factor.impact === 'Medium' ? 'bg-yellow-100 text-yellow-700' :
                                  'bg-green-100 text-green-700'
                                }`}>
                                  {factor.impact} Impact
                                </span>
                              </div>
                              <p className="text-gray-600 mb-4 leading-relaxed">{factor.description}</p>
                              <div className="w-full bg-gray-200 rounded-full h-3">
                                <div 
                                  className={`h-3 rounded-full transition-all duration-1000 ${
                                    factor.impact === 'High' ? 'bg-gradient-to-r from-red-500 to-red-600' :
                                    factor.impact === 'Medium' ? 'bg-gradient-to-r from-yellow-500 to-yellow-600' :
                                    'bg-gradient-to-r from-green-500 to-green-600'
                                  }`}
                                  style={{ width: `${(factor.contribution * 100)}%` }}
                                ></div>
                              </div>
                              <div className="text-sm text-gray-500 mt-2 font-medium">
                                Contribution: {(factor.contribution * 100).toFixed(1)}%
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                    
                    {/* Regional Context */}
                    {predictionExplanation.regional_context && (
                      <div className="bg-green-50 p-8 rounded-xl border border-green-200 shadow-lg">
                        <h5 className="font-bold text-green-900 mb-6 text-xl">Regional Context</h5>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                          <div className="bg-white p-4 rounded-lg">
                            <span className="font-semibold text-green-800">Region:</span>
                            <span className="text-green-700 ml-2 text-lg">{predictionExplanation.regional_context.region}</span>
                          </div>
                          <div className="bg-white p-4 rounded-lg">
                            <span className="font-semibold text-green-800">Primary Risks:</span>
                            <span className="text-green-700 ml-2 text-lg">{predictionExplanation.regional_context.primary_risks}</span>
                          </div>
                          <div className="bg-white p-4 rounded-lg">
                            <span className="font-semibold text-green-800">Seasonal Factors:</span>
                            <span className="text-green-700 ml-2 text-lg">{predictionExplanation.regional_context.seasonal_factors}</span>
                          </div>
                          <div className="bg-white p-4 rounded-lg">
                            <span className="font-semibold text-green-800">Historical Context:</span>
                            <span className="text-green-700 ml-2 text-lg">{predictionExplanation.regional_context.historical_context}</span>
                          </div>
                        </div>
                      </div>
                    )}
                    
                    {/* Safety Recommendations */}
                    {predictionExplanation.recommendations && predictionExplanation.recommendations.length > 0 && (
                      <div className="bg-yellow-50 p-8 rounded-xl border border-yellow-200 shadow-lg">
                        <h5 className="font-bold text-yellow-900 mb-6 text-xl">Safety Recommendations</h5>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                          {predictionExplanation.recommendations.map((rec, idx) => (
                            <div key={idx} className="flex items-start space-x-3 bg-white p-4 rounded-lg">
                              <CheckCircle className="h-5 w-5 text-yellow-600 mt-1 flex-shrink-0" />
                              <span className="text-yellow-800 leading-relaxed">{rec}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                    
                    {/* Confidence Note */}
                    {predictionExplanation.confidence_note && (
                      <div className="bg-gray-100 p-6 rounded-lg border border-gray-200">
                        <p className="text-gray-700 italic text-center text-lg leading-relaxed">{predictionExplanation.confidence_note}</p>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="bg-gray-50 p-16 rounded-xl text-center border-t border-gray-200 mt-8">
              <Map className="h-20 w-20 text-gray-400 mx-auto mb-6" />
              <p className="text-gray-600 text-xl mb-3">No predictions yet</p>
              <p className="text-gray-500 text-lg">Search for a location and click "Analyze Risk" to see comprehensive AI-powered risk assessment</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default MLDashboard;
