import React, { useState } from 'react';
import { useApp } from '../contexts/AppContext';
import {
  AcademicCapIcon,
  ChartBarIcon,
  ClockIcon,
  CogIcon,
  PlayIcon,
  StopIcon
} from '@heroicons/react/24/outline';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar
} from 'recharts';

// Sample training data
const trainingHistory = [
  { epoch: 1, loss: 0.85, accuracy: 0.62, val_loss: 0.89, val_accuracy: 0.58 },
  { epoch: 2, loss: 0.72, accuracy: 0.71, val_loss: 0.78, val_accuracy: 0.67 },
  { epoch: 3, loss: 0.61, accuracy: 0.78, val_loss: 0.69, val_accuracy: 0.73 },
  { epoch: 4, loss: 0.53, accuracy: 0.83, val_loss: 0.62, val_accuracy: 0.79 },
  { epoch: 5, loss: 0.47, accuracy: 0.87, val_loss: 0.58, val_accuracy: 0.82 },
];

const modelPerformance = [
  { model: 'Earthquake Model', accuracy: 0.91, precision: 0.89, recall: 0.87, f1: 0.88 },
  { model: 'Flood Model', accuracy: 0.86, precision: 0.84, recall: 0.88, f1: 0.86 },
  { model: 'Hurricane Model', accuracy: 0.93, precision: 0.91, recall: 0.89, f1: 0.90 },
  { model: 'Wildfire Model', accuracy: 0.82, precision: 0.79, recall: 0.85, f1: 0.82 },
];

function ModelTraining() {
  const { state, actions } = useApp();
  const [isTraining, setIsTraining] = useState(false);
  const [selectedModel, setSelectedModel] = useState('earthquake');
  const [trainingProgress, setTrainingProgress] = useState(0);
  const [currentEpoch, setCurrentEpoch] = useState(0);
  const [trainingLogs, setTrainingLogs] = useState([]);

  const modelConfigs = {
    earthquake: {
      name: 'Earthquake Prediction Model',
      description: 'Deep learning model for earthquake prediction using seismic data',
      architecture: 'LSTM + CNN',
      features: ['Seismic waves', 'Historical patterns', 'Geological features'],
      epochs: 50,
      batchSize: 32,
      learningRate: 0.001
    },
    flood: {
      name: 'Flood Risk Model',
      description: 'Multi-modal model combining satellite imagery and weather data',
      architecture: 'ResNet + XGBoost',
      features: ['Satellite imagery', 'Precipitation', 'Topography', 'River levels'],
      epochs: 30,
      batchSize: 16,
      learningRate: 0.0005
    },
    hurricane: {
      name: 'Hurricane Track Model',
      description: 'Ensemble model for hurricane path and intensity prediction',
      architecture: 'Ensemble (LSTM + RF)',
      features: ['Wind patterns', 'Sea temperature', 'Atmospheric pressure'],
      epochs: 40,
      batchSize: 24,
      learningRate: 0.002
    }
  };

  const startTraining = async () => {
    setIsTraining(true);
    setTrainingProgress(0);
    setCurrentEpoch(0);
    setTrainingLogs([]);

    const config = modelConfigs[selectedModel];
    
    actions.addNotification({
      type: 'info',
      title: 'Training Started',
      message: `Starting training for ${config.name}`
    });

    // Simulate training progress
    for (let epoch = 1; epoch <= config.epochs; epoch++) {
      await new Promise(resolve => setTimeout(resolve, 200)); // Simulate epoch time
      
      setCurrentEpoch(epoch);
      setTrainingProgress((epoch / config.epochs) * 100);
      
      // Add log entry
      const loss = Math.max(0.1, 0.9 - (epoch * 0.02) + Math.random() * 0.1);
      const accuracy = Math.min(0.95, 0.5 + (epoch * 0.01) + Math.random() * 0.05);
      
      setTrainingLogs(prev => [...prev, {
        epoch,
        timestamp: new Date().toLocaleTimeString(),
        loss: loss.toFixed(4),
        accuracy: accuracy.toFixed(4),
        message: `Epoch ${epoch}/${config.epochs} - Loss: ${loss.toFixed(4)} - Accuracy: ${accuracy.toFixed(4)}`
      }]);

      // Update progress in context
      actions.setTrainingProgress({
        model: selectedModel,
        epoch,
        totalEpochs: config.epochs,
        loss,
        accuracy,
        progress: (epoch / config.epochs) * 100
      });
    }

    setIsTraining(false);
    actions.addNotification({
      type: 'success',
      title: 'Training Complete',
      message: `${config.name} training completed successfully`
    });
  };

  const stopTraining = () => {
    setIsTraining(false);
    actions.addNotification({
      type: 'warning',
      title: 'Training Stopped',
      message: 'Training process has been stopped'
    });
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="md:flex md:items-center md:justify-between">
        <div className="flex-1 min-w-0">
          <h2 className="text-2xl font-bold leading-7 text-gray-900 sm:text-3xl sm:truncate">
            Model Training & Evaluation
          </h2>
          <p className="mt-1 text-sm text-gray-500">
            Train and evaluate machine learning models for disaster prediction
          </p>
        </div>
      </div>

      {/* Training Control Panel */}
      <div className="bg-white shadow-custom rounded-lg p-6">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Training Configuration</h3>
        
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Select Model
              </label>
              <select
                value={selectedModel}
                onChange={(e) => setSelectedModel(e.target.value)}
                disabled={isTraining}
                className="form-select w-full"
              >
                <option value="earthquake">Earthquake Prediction Model</option>
                <option value="flood">Flood Risk Model</option>
                <option value="hurricane">Hurricane Track Model</option>
              </select>
            </div>

            <div className="bg-gray-50 p-4 rounded-lg">
              <h4 className="font-medium text-gray-900 mb-2">
                {modelConfigs[selectedModel].name}
              </h4>
              <p className="text-sm text-gray-600 mb-3">
                {modelConfigs[selectedModel].description}
              </p>
              
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <span className="font-medium">Architecture:</span>
                  <p className="text-gray-600">{modelConfigs[selectedModel].architecture}</p>
                </div>
                <div>
                  <span className="font-medium">Epochs:</span>
                  <p className="text-gray-600">{modelConfigs[selectedModel].epochs}</p>
                </div>
                <div>
                  <span className="font-medium">Batch Size:</span>
                  <p className="text-gray-600">{modelConfigs[selectedModel].batchSize}</p>
                </div>
                <div>
                  <span className="font-medium">Learning Rate:</span>
                  <p className="text-gray-600">{modelConfigs[selectedModel].learningRate}</p>
                </div>
              </div>
              
              <div className="mt-3">
                <span className="font-medium">Features:</span>
                <div className="flex flex-wrap gap-1 mt-1">
                  {modelConfigs[selectedModel].features.map((feature, index) => (
                    <span key={index} className="badge-info">
                      {feature}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </div>

          <div className="space-y-4">
            {/* Training Progress */}
            {isTraining && (
              <div className="bg-blue-50 p-4 rounded-lg">
                <div className="flex items-center justify-between mb-2">
                  <h4 className="font-medium text-blue-900">Training Progress</h4>
                  <span className="text-sm text-blue-700">
                    Epoch {currentEpoch}/{modelConfigs[selectedModel].epochs}
                  </span>
                </div>
                
                <div className="w-full bg-blue-200 rounded-full h-2 mb-2">
                  <div
                    className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                    style={{ width: `${trainingProgress}%` }}
                  ></div>
                </div>
                
                <div className="text-sm text-blue-700">
                  {trainingProgress.toFixed(1)}% Complete
                </div>
              </div>
            )}

            {/* Training Controls */}
            <div className="flex space-x-3">
              {!isTraining ? (
                <button
                  onClick={startTraining}
                  className="btn-primary flex items-center space-x-2"
                >
                  <PlayIcon className="h-4 w-4" />
                  <span>Start Training</span>
                </button>
              ) : (
                <button
                  onClick={stopTraining}
                  className="btn-danger flex items-center space-x-2"
                >
                  <StopIcon className="h-4 w-4" />
                  <span>Stop Training</span>
                </button>
              )}
              
              <button className="btn-secondary flex items-center space-x-2">
                <CogIcon className="h-4 w-4" />
                <span>Configure</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Training Metrics */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Training History Chart */}
        <div className="bg-white shadow-custom rounded-lg p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Training History</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={trainingHistory}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="epoch" />
              <YAxis />
              <Tooltip />
              <Line type="monotone" dataKey="loss" stroke="#EF4444" name="Training Loss" />
              <Line type="monotone" dataKey="val_loss" stroke="#F59E0B" name="Validation Loss" />
              <Line type="monotone" dataKey="accuracy" stroke="#10B981" name="Training Accuracy" />
              <Line type="monotone" dataKey="val_accuracy" stroke="#3B82F6" name="Validation Accuracy" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Model Performance Comparison */}
        <div className="bg-white shadow-custom rounded-lg p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Model Performance</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={modelPerformance}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="model" angle={-45} textAnchor="end" height={80} />
              <YAxis />
              <Tooltip formatter={(value) => [`${(value * 100).toFixed(1)}%`, 'Score']} />
              <Bar dataKey="accuracy" fill="#3B82F6" name="Accuracy" />
              <Bar dataKey="precision" fill="#10B981" name="Precision" />
              <Bar dataKey="recall" fill="#F59E0B" name="Recall" />
              <Bar dataKey="f1" fill="#8B5CF6" name="F1 Score" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Training Logs */}
      <div className="bg-white shadow-custom rounded-lg p-6">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Training Logs</h3>
        <div className="bg-gray-900 text-green-400 p-4 rounded-lg h-64 overflow-y-auto custom-scrollbar font-mono text-sm">
          {trainingLogs.length > 0 ? (
            trainingLogs.map((log, index) => (
              <div key={index} className="mb-1">
                <span className="text-gray-500">[{log.timestamp}]</span> {log.message}
              </div>
            ))
          ) : (
            <div className="text-gray-500">No training logs available. Start training to see logs.</div>
          )}
        </div>
      </div>

      {/* Model Status Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-white p-6 rounded-lg shadow-custom">
          <div className="flex items-center">
            <AcademicCapIcon className="h-8 w-8 text-blue-600" />
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Models Trained</p>
              <p className="text-2xl font-semibold text-gray-900">4</p>
            </div>
          </div>
        </div>

        <div className="bg-white p-6 rounded-lg shadow-custom">
          <div className="flex items-center">
            <ChartBarIcon className="h-8 w-8 text-green-600" />
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Avg Accuracy</p>
              <p className="text-2xl font-semibold text-gray-900">88.2%</p>
            </div>
          </div>
        </div>

        <div className="bg-white p-6 rounded-lg shadow-custom">
          <div className="flex items-center">
            <ClockIcon className="h-8 w-8 text-purple-600" />
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Training Time</p>
              <p className="text-2xl font-semibold text-gray-900">2.4h</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default ModelTraining;
