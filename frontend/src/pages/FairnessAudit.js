import React, { useEffect, useState } from 'react';
import { useApp } from '../contexts/AppContext';
import {
  ShieldCheckIcon,
  ExclamationTriangleIcon,
  ChartBarIcon,
  UserGroupIcon,
  MapIcon,
  ClockIcon
} from '@heroicons/react/24/outline';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  LineChart,
  Line,
  ScatterChart,
  Scatter
} from 'recharts';

// Sample fairness data
const fairnessMetrics = {
  overall_score: 0.847,
  demographic_parity: 0.823,
  equal_opportunity: 0.891,
  predictive_parity: 0.776,
  calibration: 0.834,
  geographic_bias: 0.902,
  temporal_stability: 0.867
};

const biasDetection = [
  { group: 'Urban Areas', bias_score: 0.12, population: 2.1, accuracy: 0.89 },
  { group: 'Rural Areas', bias_score: 0.23, population: 1.3, accuracy: 0.76 },
  { group: 'Coastal Regions', bias_score: 0.08, population: 0.8, accuracy: 0.91 },
  { group: 'Mountain Regions', bias_score: 0.31, population: 0.4, accuracy: 0.71 },
  { group: 'Desert Areas', bias_score: 0.19, population: 0.2, accuracy: 0.82 }
];

const fairnessHistory = [
  { date: '2024-01-01', overall: 0.82, demographic: 0.79, geographic: 0.85 },
  { date: '2024-01-08', overall: 0.84, demographic: 0.81, geographic: 0.87 },
  { date: '2024-01-15', overall: 0.85, demographic: 0.82, geographic: 0.90 },
];

const radarData = [
  { metric: 'Demographic Parity', value: 82.3, fullMark: 100 },
  { metric: 'Equal Opportunity', value: 89.1, fullMark: 100 },
  { metric: 'Predictive Parity', value: 77.6, fullMark: 100 },
  { metric: 'Calibration', value: 83.4, fullMark: 100 },
  { metric: 'Geographic Bias', value: 90.2, fullMark: 100 },
  { metric: 'Temporal Stability', value: 86.7, fullMark: 100 }
];

function FairnessAudit() {
  const { state, actions } = useApp();
  const { fairnessMetrics: liveFairnessMetrics, loading } = state;
  const [selectedModel, setSelectedModel] = useState('disaster_prediction_v2');
  const [auditInProgress, setAuditInProgress] = useState(false);
  const [lastAuditTime, setLastAuditTime] = useState(new Date());

  useEffect(() => {
    actions.fetchFairnessMetrics();
  }, []);

  const runFairnessAudit = async () => {
    setAuditInProgress(true);
    try {
      await actions.runFairnessAudit(selectedModel);
      setLastAuditTime(new Date());
      actions.addNotification({
        type: 'success',
        title: 'Audit Complete',
        message: 'Fairness audit has been completed successfully'
      });
    } catch (error) {
      actions.addNotification({
        type: 'error',
        title: 'Audit Failed',
        message: 'Failed to complete fairness audit'
      });
    } finally {
      setAuditInProgress(false);
    }
  };

  const MetricCard = ({ title, value, target = 0.9, icon: Icon, description }) => {
    const percentage = (value * 100).toFixed(1);
    const targetPercentage = (target * 100).toFixed(0);
    const isGood = value >= target;
    
    return (
      <div className="bg-white p-6 rounded-lg shadow-custom border border-gray-200">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <Icon className={`h-8 w-8 ${isGood ? 'text-green-600' : 'text-yellow-600'}`} />
            <div>
              <h3 className="text-lg font-medium text-gray-900">{title}</h3>
              <p className="text-sm text-gray-500">{description}</p>
            </div>
          </div>
          <div className="text-right">
            <div className={`text-3xl font-bold ${isGood ? 'text-green-600' : 'text-yellow-600'}`}>
              {percentage}%
            </div>
            <div className="text-sm text-gray-500">Target: {targetPercentage}%</div>
          </div>
        </div>
        <div className="mt-4">
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div
              className={`h-2 rounded-full ${isGood ? 'bg-green-500' : 'bg-yellow-500'}`}
              style={{ width: `${Math.min(percentage, 100)}%` }}
            ></div>
          </div>
        </div>
      </div>
    );
  };

  const BiasAlert = ({ group, biasScore, severity }) => (
    <div className={`p-4 rounded-lg border-l-4 ${
      severity === 'high' ? 'bg-red-50 border-red-400' :
      severity === 'medium' ? 'bg-yellow-50 border-yellow-400' :
      'bg-green-50 border-green-400'
    }`}>
      <div className="flex items-center">
        <ExclamationTriangleIcon className={`h-5 w-5 ${
          severity === 'high' ? 'text-red-400' :
          severity === 'medium' ? 'text-yellow-400' :
          'text-green-400'
        }`} />
        <div className="ml-3">
          <h4 className={`text-sm font-medium ${
            severity === 'high' ? 'text-red-800' :
            severity === 'medium' ? 'text-yellow-800' :
            'text-green-800'
          }`}>
            {group} - Bias Score: {(biasScore * 100).toFixed(1)}%
          </h4>
          <p className={`text-sm ${
            severity === 'high' ? 'text-red-700' :
            severity === 'medium' ? 'text-yellow-700' :
            'text-green-700'
          }`}>
            {severity === 'high' ? 'Requires immediate attention' :
             severity === 'medium' ? 'Monitor closely' :
             'Within acceptable range'}
          </p>
        </div>
      </div>
    </div>
  );

  const getBiasSeverity = (score) => {
    if (score > 0.25) return 'high';
    if (score > 0.15) return 'medium';
    return 'low';
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="md:flex md:items-center md:justify-between">
        <div className="flex-1 min-w-0">
          <h2 className="text-2xl font-bold leading-7 text-gray-900 sm:text-3xl sm:truncate">
            AI Fairness Audit
          </h2>
          <p className="mt-1 text-sm text-gray-500">
            Monitor and ensure fairness across geographic and demographic groups
          </p>
        </div>
        <div className="mt-4 flex space-x-3 md:mt-0 md:ml-4">
          <select
            value={selectedModel}
            onChange={(e) => setSelectedModel(e.target.value)}
            className="form-select"
          >
            <option value="disaster_prediction_v2">Disaster Prediction v2</option>
            <option value="earthquake_model">Earthquake Model</option>
            <option value="flood_model">Flood Model</option>
            <option value="hurricane_model">Hurricane Model</option>
          </select>
          <button
            onClick={runFairnessAudit}
            disabled={auditInProgress}
            className={`btn-primary ${auditInProgress ? 'opacity-50 cursor-not-allowed' : ''}`}
          >
            {auditInProgress ? (
              <div className="flex items-center space-x-2">
                <div className="spinner h-4 w-4"></div>
                <span>Running Audit...</span>
              </div>
            ) : (
              'Run Fairness Audit'
            )}
          </button>
        </div>
      </div>

      {/* Overall Score */}
      <div className="bg-gradient-to-r from-primary-600 to-primary-700 rounded-lg p-6 text-white">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-medium">Overall Fairness Score</h3>
            <p className="text-primary-100">Last updated: {lastAuditTime.toLocaleString()}</p>
          </div>
          <div className="text-right">
            <div className="text-4xl font-bold">{(fairnessMetrics.overall_score * 100).toFixed(1)}%</div>
            <div className="text-primary-100">Target: 85%</div>
          </div>
        </div>
        <div className="mt-4 w-full bg-primary-500 rounded-full h-3">
          <div
            className="h-3 bg-white rounded-full"
            style={{ width: `${fairnessMetrics.overall_score * 100}%` }}
          ></div>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        <MetricCard
          title="Demographic Parity"
          value={fairnessMetrics.demographic_parity}
          icon={UserGroupIcon}
          description="Equal prediction rates across groups"
        />
        <MetricCard
          title="Equal Opportunity"
          value={fairnessMetrics.equal_opportunity}
          icon={ShieldCheckIcon}
          description="Equal true positive rates"
        />
        <MetricCard
          title="Geographic Bias"
          value={fairnessMetrics.geographic_bias}
          icon={MapIcon}
          description="Consistent performance across regions"
        />
      </div>

      {/* Detailed Analysis */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Radar Chart */}
        <div className="bg-white shadow-custom rounded-lg p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Fairness Metrics Overview</h3>
          <ResponsiveContainer width="100%" height={300}>
            <RadarChart data={radarData}>
              <PolarGrid />
              <PolarAngleAxis dataKey="metric" tick={{ fontSize: 12 }} />
              <PolarRadiusAxis angle={90} domain={[0, 100]} tick={false} />
              <Radar
                name="Current Score"
                dataKey="value"
                stroke="#3B82F6"
                fill="#3B82F6"
                fillOpacity={0.2}
                strokeWidth={2}
              />
            </RadarChart>
          </ResponsiveContainer>
        </div>

        {/* Bias Detection */}
        <div className="bg-white shadow-custom rounded-lg p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Bias Detection by Group</h3>
          <ResponsiveContainer width="100%" height={300}>
            <ScatterChart data={biasDetection}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="population" name="Population (M)" />
              <YAxis dataKey="bias_score" name="Bias Score" />
              <Tooltip 
                formatter={(value, name) => [
                  name === 'bias_score' ? `${(value * 100).toFixed(1)}%` : value,
                  name === 'bias_score' ? 'Bias Score' : 'Population (M)'
                ]}
                labelFormatter={(label, payload) => payload[0]?.payload?.group || ''}
              />
              <Scatter fill="#EF4444" />
            </ScatterChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Bias Alerts */}
      <div className="bg-white shadow-custom rounded-lg p-6">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Bias Alerts</h3>
        <div className="space-y-3">
          {biasDetection.map((item) => (
            <BiasAlert
              key={item.group}
              group={item.group}
              biasScore={item.bias_score}
              severity={getBiasSeverity(item.bias_score)}
            />
          ))}
        </div>
      </div>

      {/* Historical Trends */}
      <div className="bg-white shadow-custom rounded-lg p-6">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Fairness Trends Over Time</h3>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={fairnessHistory}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="date" />
            <YAxis domain={[0.7, 1]} />
            <Tooltip formatter={(value) => [`${(value * 100).toFixed(1)}%`, 'Score']} />
            <Line type="monotone" dataKey="overall" stroke="#3B82F6" strokeWidth={2} name="Overall" />
            <Line type="monotone" dataKey="demographic" stroke="#10B981" strokeWidth={2} name="Demographic" />
            <Line type="monotone" dataKey="geographic" stroke="#F59E0B" strokeWidth={2} name="Geographic" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Recommendations */}
      <div className="bg-white shadow-custom rounded-lg p-6">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Recommendations</h3>
        <div className="space-y-4">
          <div className="flex items-start space-x-3">
            <ExclamationTriangleIcon className="h-5 w-5 text-yellow-500 mt-0.5" />
            <div>
              <h4 className="font-medium text-gray-900">Improve Mountain Region Coverage</h4>
              <p className="text-sm text-gray-600">
                Bias score of 31% in mountain regions suggests need for more diverse training data from these areas.
              </p>
            </div>
          </div>
          <div className="flex items-start space-x-3">
            <ShieldCheckIcon className="h-5 w-5 text-green-500 mt-0.5" />
            <div>
              <h4 className="font-medium text-gray-900">Coastal Performance Excellent</h4>
              <p className="text-sm text-gray-600">
                Model shows excellent fairness metrics for coastal regions with 8% bias score.
              </p>
            </div>
          </div>
          <div className="flex items-start space-x-3">
            <ChartBarIcon className="h-5 w-5 text-blue-500 mt-0.5" />
            <div>
              <h4 className="font-medium text-gray-900">Monitor Rural Areas</h4>
              <p className="text-sm text-gray-600">
                Continue monitoring rural area performance to maintain current improvement trend.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default FairnessAudit;
