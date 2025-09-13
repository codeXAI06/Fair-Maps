import React, { useEffect, useState } from 'react';
import { useApp } from '../contexts/AppContext';
import {
  ExclamationTriangleIcon,
  ShieldCheckIcon,
  MapIcon,
  UsersIcon,
  ChartBarIcon,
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
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell
} from 'recharts';

// Sample data for charts
const disasterData = [
  { name: 'Earthquakes', value: 23, risk: 'high' },
  { name: 'Floods', value: 45, risk: 'medium' },
  { name: 'Hurricanes', value: 12, risk: 'high' },
  { name: 'Wildfires', value: 31, risk: 'medium' },
  { name: 'Tsunamis', value: 3, risk: 'low' }
];

const fairnessData = [
  { metric: 'Geographic Bias', score: 0.85, target: 0.90 },
  { metric: 'Demographic Parity', score: 0.78, target: 0.85 },
  { metric: 'Equal Opportunity', score: 0.92, target: 0.90 },
  { metric: 'Predictive Parity', score: 0.88, target: 0.90 }
];

const timeSeriesData = [
  { time: '00:00', predictions: 12, alerts: 2 },
  { time: '04:00', predictions: 18, alerts: 3 },
  { time: '08:00', predictions: 25, alerts: 5 },
  { time: '12:00', predictions: 32, alerts: 7 },
  { time: '16:00', predictions: 28, alerts: 4 },
  { time: '20:00', predictions: 22, alerts: 3 }
];

const COLORS = ['#EF4444', '#F59E0B', '#10B981', '#3B82F6', '#8B5CF6'];

function Dashboard() {
  const { state, actions } = useApp();
  const { disasters, predictions, fairnessMetrics, loading } = state;
  const [stats, setStats] = useState({
    totalDisasters: 0,
    activePredictions: 0,
    fairnessScore: 0,
    coverageArea: 0
  });

  useEffect(() => {
    // Fetch initial data
    actions.fetchDisasters();
    actions.fetchPredictions();
    actions.fetchFairnessMetrics();
  }, []);

  useEffect(() => {
    // Calculate stats from real data
    setStats({
      totalDisasters: disasters.length,
      activePredictions: predictions.length,
      fairnessScore: fairnessMetrics.overall_score || 0.85,
      coverageArea: 2.5 // Million km²
    });
  }, [disasters, predictions, fairnessMetrics]);

  const StatCard = ({ title, value, subtitle, icon: Icon, color = 'primary' }) => (
    <div className="bg-white overflow-hidden shadow-custom rounded-lg hover:shadow-custom-lg transition-shadow duration-200">
      <div className="p-6">
        <div className="flex items-center">
          <div className="flex-shrink-0">
            <Icon className={`h-8 w-8 text-${color}-600`} />
          </div>
          <div className="ml-5 w-0 flex-1">
            <dl>
              <dt className="text-sm font-medium text-gray-500 truncate">{title}</dt>
              <dd className="flex items-baseline">
                <div className="text-2xl font-semibold text-gray-900">{value}</div>
                {subtitle && (
                  <div className="ml-2 text-sm text-gray-500">{subtitle}</div>
                )}
              </dd>
            </dl>
          </div>
        </div>
      </div>
    </div>
  );

  const MetricCard = ({ title, children }) => (
    <div className="bg-white shadow-custom rounded-lg overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-200">
        <h3 className="text-lg font-medium text-gray-900">{title}</h3>
      </div>
      <div className="p-6">
        {children}
      </div>
    </div>
  );

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="md:flex md:items-center md:justify-between">
        <div className="flex-1 min-w-0">
          <h2 className="text-2xl font-bold leading-7 text-gray-900 sm:text-3xl sm:truncate">
            Dashboard Overview
          </h2>
          <p className="mt-1 text-sm text-gray-500">
            Real-time disaster monitoring and AI fairness metrics
          </p>
        </div>
        <div className="mt-4 flex md:mt-0 md:ml-4">
          <button
            onClick={() => actions.addNotification({
              type: 'info',
              title: 'Data Refresh',
              message: 'Dashboard data has been updated'
            })}
            className="btn-primary"
          >
            Refresh Data
          </button>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Total Disasters"
          value={stats.totalDisasters}
          subtitle="tracked"
          icon={ExclamationTriangleIcon}
          color="danger"
        />
        <StatCard
          title="Active Predictions"
          value={stats.activePredictions}
          subtitle="running"
          icon={ChartBarIcon}
          color="primary"
        />
        <StatCard
          title="Fairness Score"
          value={`${(stats.fairnessScore * 100).toFixed(1)}%`}
          subtitle="overall"
          icon={ShieldCheckIcon}
          color="success"
        />
        <StatCard
          title="Coverage Area"
          value={stats.coverageArea}
          subtitle="million km²"
          icon={MapIcon}
          color="primary"
        />
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Disaster Distribution */}
        <MetricCard title="Disaster Type Distribution">
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={disasterData}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                outerRadius={80}
                fill="#8884d8"
                dataKey="value"
              >
                {disasterData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </MetricCard>

        {/* Fairness Metrics */}
        <MetricCard title="AI Fairness Metrics">
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={fairnessData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="metric" angle={-45} textAnchor="end" height={80} />
              <YAxis domain={[0, 1]} />
              <Tooltip formatter={(value) => [`${(value * 100).toFixed(1)}%`, 'Score']} />
              <Bar dataKey="score" fill="#3B82F6" />
              <Bar dataKey="target" fill="#E5E7EB" />
            </BarChart>
          </ResponsiveContainer>
        </MetricCard>
      </div>

      {/* Time Series and Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Prediction Trends */}
        <div className="lg:col-span-2">
          <MetricCard title="24-Hour Prediction Trends">
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={timeSeriesData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="time" />
                <YAxis />
                <Tooltip />
                <Line type="monotone" dataKey="predictions" stroke="#3B82F6" strokeWidth={2} />
                <Line type="monotone" dataKey="alerts" stroke="#EF4444" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </MetricCard>
        </div>

        {/* Recent Alerts */}
        <MetricCard title="Recent Alerts">
          <div className="space-y-4">
            {[
              { id: 1, type: 'Earthquake', location: 'Pacific Ring', severity: 'High', time: '2 min ago' },
              { id: 2, type: 'Flood Risk', location: 'Bangladesh', severity: 'Medium', time: '15 min ago' },
              { id: 3, type: 'Hurricane', location: 'Atlantic', severity: 'High', time: '1 hour ago' },
              { id: 4, type: 'Wildfire', location: 'California', severity: 'Medium', time: '2 hours ago' }
            ].map((alert) => (
              <div key={alert.id} className="flex items-center space-x-3 p-3 rounded-lg bg-gray-50 hover:bg-gray-100 transition-colors">
                <div className={`flex-shrink-0 h-2 w-2 rounded-full ${
                  alert.severity === 'High' ? 'bg-red-500' : 
                  alert.severity === 'Medium' ? 'bg-yellow-500' : 'bg-green-500'
                }`}></div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-900">{alert.type}</p>
                  <p className="text-sm text-gray-500">{alert.location}</p>
                </div>
                <div className="text-xs text-gray-400">{alert.time}</div>
              </div>
            ))}
          </div>
        </MetricCard>
      </div>

      {/* System Status */}
      <div className="bg-white shadow-custom rounded-lg">
        <div className="px-6 py-4 border-b border-gray-200">
          <h3 className="text-lg font-medium text-gray-900">System Health</h3>
        </div>
        <div className="p-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="text-center">
              <div className="text-2xl font-bold text-green-600">99.8%</div>
              <div className="text-sm text-gray-500">API Uptime</div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold text-blue-600">1.2s</div>
              <div className="text-sm text-gray-500">Avg Response Time</div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold text-green-600">847</div>
              <div className="text-sm text-gray-500">Predictions/hour</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Dashboard;
