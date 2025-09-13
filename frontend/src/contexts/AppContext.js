import React, { createContext, useContext, useReducer, useEffect } from 'react';
import axios from 'axios';

// Initial state
const initialState = {
  // User and authentication
  user: null,
  isAuthenticated: false,
  
  // Application state
  loading: false,
  error: null,
  
  // Data state
  disasters: [],
  predictions: [],
  fairnessMetrics: {},
  dataSources: [],
  
  // Map state
  mapCenter: [20.0, 77.0], // Center on India/Asia for better default view
  mapZoom: 4,
  selectedDisaster: null,
  
  // UI state
  sidebarOpen: true,
  darkMode: false,
  notifications: [],
  
  // Model state
  models: [],
  activeModel: null,
  trainingProgress: null
};

// Action types
const actionTypes = {
  SET_LOADING: 'SET_LOADING',
  SET_ERROR: 'SET_ERROR',
  CLEAR_ERROR: 'CLEAR_ERROR',
  
  // Data actions
  SET_DISASTERS: 'SET_DISASTERS',
  ADD_DISASTER: 'ADD_DISASTER',
  UPDATE_DISASTER: 'UPDATE_DISASTER',
  SET_PREDICTIONS: 'SET_PREDICTIONS',
  SET_FAIRNESS_METRICS: 'SET_FAIRNESS_METRICS',
  SET_DATA_SOURCES: 'SET_DATA_SOURCES',
  
  // Map actions
  SET_MAP_CENTER: 'SET_MAP_CENTER',
  SET_MAP_ZOOM: 'SET_MAP_ZOOM',
  SET_SELECTED_DISASTER: 'SET_SELECTED_DISASTER',
  
  // UI actions
  TOGGLE_SIDEBAR: 'TOGGLE_SIDEBAR',
  TOGGLE_DARK_MODE: 'TOGGLE_DARK_MODE',
  ADD_NOTIFICATION: 'ADD_NOTIFICATION',
  REMOVE_NOTIFICATION: 'REMOVE_NOTIFICATION',
  
  // Model actions
  SET_MODELS: 'SET_MODELS',
  SET_ACTIVE_MODEL: 'SET_ACTIVE_MODEL',
  SET_TRAINING_PROGRESS: 'SET_TRAINING_PROGRESS'
};

// Reducer
function appReducer(state, action) {
  switch (action.type) {
    case actionTypes.SET_LOADING:
      return { ...state, loading: action.payload };
    
    case actionTypes.SET_ERROR:
      return { ...state, error: action.payload, loading: false };
    
    case actionTypes.CLEAR_ERROR:
      return { ...state, error: null };
    
    case actionTypes.SET_DISASTERS:
      return { ...state, disasters: action.payload };
    
    case actionTypes.ADD_DISASTER:
      return { ...state, disasters: [...state.disasters, action.payload] };
    
    case actionTypes.UPDATE_DISASTER:
      return {
        ...state,
        disasters: state.disasters.map(disaster =>
          disaster.id === action.payload.id ? action.payload : disaster
        )
      };
    
    case actionTypes.SET_PREDICTIONS:
      return { ...state, predictions: action.payload };
    
    case actionTypes.SET_FAIRNESS_METRICS:
      return { ...state, fairnessMetrics: action.payload };
    
    case actionTypes.SET_DATA_SOURCES:
      return { ...state, dataSources: action.payload };
    
    case actionTypes.SET_MAP_CENTER:
      return { ...state, mapCenter: action.payload };
    
    case actionTypes.SET_MAP_ZOOM:
      return { ...state, mapZoom: action.payload };
    
    case actionTypes.SET_SELECTED_DISASTER:
      return { ...state, selectedDisaster: action.payload };
    
    case actionTypes.TOGGLE_SIDEBAR:
      return { ...state, sidebarOpen: !state.sidebarOpen };
    
    case actionTypes.TOGGLE_DARK_MODE:
      return { ...state, darkMode: !state.darkMode };
    
    case actionTypes.ADD_NOTIFICATION:
      return {
        ...state,
        notifications: [...state.notifications, { ...action.payload, id: Date.now() }]
      };
    
    case actionTypes.REMOVE_NOTIFICATION:
      return {
        ...state,
        notifications: state.notifications.filter(notif => notif.id !== action.payload)
      };
    
    case actionTypes.SET_MODELS:
      return { ...state, models: action.payload };
    
    case actionTypes.SET_ACTIVE_MODEL:
      return { ...state, activeModel: action.payload };
    
    case actionTypes.SET_TRAINING_PROGRESS:
      return { ...state, trainingProgress: action.payload };
    
    default:
      return state;
  }
}

// Create context
const AppContext = createContext();

// Provider component
export function AppProvider({ children }) {
  const [state, dispatch] = useReducer(appReducer, initialState);

  // API configuration
  const api = axios.create({
    baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000',
    timeout: 10000,
  });

  // Action creators
  const actions = {
    setLoading: (loading) => dispatch({ type: actionTypes.SET_LOADING, payload: loading }),
    setError: (error) => dispatch({ type: actionTypes.SET_ERROR, payload: error }),
    clearError: () => dispatch({ type: actionTypes.CLEAR_ERROR }),
    
    // Data actions
    setDisasters: (disasters) => dispatch({ type: actionTypes.SET_DISASTERS, payload: disasters }),
    addDisaster: (disaster) => dispatch({ type: actionTypes.ADD_DISASTER, payload: disaster }),
    updateDisaster: (disaster) => dispatch({ type: actionTypes.UPDATE_DISASTER, payload: disaster }),
    setPredictions: (predictions) => dispatch({ type: actionTypes.SET_PREDICTIONS, payload: predictions }),
    setFairnessMetrics: (metrics) => dispatch({ type: actionTypes.SET_FAIRNESS_METRICS, payload: metrics }),
    setDataSources: (sources) => dispatch({ type: actionTypes.SET_DATA_SOURCES, payload: sources }),
    
    // Map actions
    setMapCenter: (center) => dispatch({ type: actionTypes.SET_MAP_CENTER, payload: center }),
    setMapZoom: (zoom) => dispatch({ type: actionTypes.SET_MAP_ZOOM, payload: zoom }),
    setSelectedDisaster: (disaster) => dispatch({ type: actionTypes.SET_SELECTED_DISASTER, payload: disaster }),
    
    // UI actions
    toggleSidebar: () => dispatch({ type: actionTypes.TOGGLE_SIDEBAR }),
    toggleDarkMode: () => dispatch({ type: actionTypes.TOGGLE_DARK_MODE }),
    addNotification: (notification) => dispatch({ type: actionTypes.ADD_NOTIFICATION, payload: notification }),
    removeNotification: (id) => dispatch({ type: actionTypes.REMOVE_NOTIFICATION, payload: id }),
    
    // Model actions
    setModels: (models) => dispatch({ type: actionTypes.SET_MODELS, payload: models }),
    setActiveModel: (model) => dispatch({ type: actionTypes.SET_ACTIVE_MODEL, payload: model }),
    setTrainingProgress: (progress) => dispatch({ type: actionTypes.SET_TRAINING_PROGRESS, payload: progress }),
    
    // API actions
    async fetchDisasters() {
      try {
        actions.setLoading(true);
        const response = await fetch('http://localhost:8000/api/disasters');
        const data = await response.json();
        actions.setDisasters(data);
      } catch (error) {
        actions.setError('Failed to fetch disasters');
        console.error('Error fetching disasters:', error);
      } finally {
        actions.setLoading(false);
      }
    },
    
    async fetchPredictions(params = {}) {
      try {
        actions.setLoading(true);
        const queryParams = new URLSearchParams(params).toString();
        const url = `http://localhost:8000/api/analytics/dashboard${queryParams ? '?' + queryParams : ''}`;
        const response = await fetch(url);
        const data = await response.json();
        actions.setPredictions(data);
      } catch (error) {
        actions.setError('Failed to fetch predictions');
        console.error('Error fetching predictions:', error);
      } finally {
        actions.setLoading(false);
      }
    },
    
    async fetchFairnessMetrics() {
      try {
        actions.setLoading(true);
        const response = await fetch('http://localhost:8000/api/analytics/fairness');
        const data = await response.json();
        actions.setFairnessMetrics(data);
      } catch (error) {
        actions.setError('Failed to fetch fairness metrics');
        console.error('Error fetching fairness metrics:', error);
      } finally {
        actions.setLoading(false);
      }
    },
    
    async fetchDataSources() {
      try {
        actions.setLoading(true);
        // Create mock data sources for now since we don't have this endpoint yet
        const mockDataSources = [
          { id: 1, name: 'Twitter API', status: 'active', type: 'social_media' },
          { id: 2, name: 'Weather API', status: 'active', type: 'weather' },
          { id: 3, name: 'OpenRouteService API', status: 'active', type: 'routing' }
        ];
        actions.setDataSources(mockDataSources);
      } catch (error) {
        actions.setError('Failed to fetch data sources');
        console.error('Error fetching data sources:', error);
      } finally {
        actions.setLoading(false);
      }
    },
    
    async runFairnessAudit(modelId) {
      try {
        actions.setLoading(true);
        const response = await fetch('http://localhost:8000/api/analytics/fairness');
        const data = await response.json();
        actions.setFairnessMetrics(data);
        actions.addNotification({
          type: 'success',
          title: 'Fairness Audit Complete',
          message: 'Fairness audit has been completed successfully'
        });
      } catch (error) {
        actions.setError('Failed to run fairness audit');
        actions.addNotification({
          type: 'error',
          title: 'Audit Failed',
          message: 'Failed to run fairness audit'
        });
        console.error('Error running fairness audit:', error);
      } finally {
        actions.setLoading(false);
      }
    }
  };

  // Load initial data
  useEffect(() => {
    actions.fetchDisasters();
    actions.fetchDataSources();
  }, []);

  // Auto-remove notifications after 5 seconds
  useEffect(() => {
    state.notifications.forEach(notification => {
      if (notification.id) {
        setTimeout(() => {
          actions.removeNotification(notification.id);
        }, 5000);
      }
    });
  }, [state.notifications]);

  const value = {
    state,
    actions,
    api
  };

  return (
    <AppContext.Provider value={value}>
      {children}
    </AppContext.Provider>
  );
}

// Custom hook to use the context
export function useApp() {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within an AppProvider');
  }
  return context;
}

export default AppContext;
