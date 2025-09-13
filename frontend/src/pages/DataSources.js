import React, { useState, useEffect } from 'react';
import { useApp } from '../contexts/AppContext';
import {
  CloudIcon,
  CircleStackIcon,
  GlobeAltIcon,
  SignalIcon,
  CheckCircleIcon,
  XCircleIcon,
  ClockIcon
} from '@heroicons/react/24/outline';

// Sample data sources
const dataSources = [
  {
    id: 1,
    name: 'Google Earth Engine',
    type: 'Satellite Imagery',
    status: 'active',
    lastUpdate: '2024-01-15T14:30:00Z',
    coverage: 'Global',
    resolution: '30m',
    updateFrequency: 'Daily',
    dataPoints: 2847392,
    description: 'High-resolution satellite imagery for disaster monitoring'
  },
  {
    id: 2,
    name: 'OpenStreetMap',
    type: 'Geographic Data',
    status: 'active',
    lastUpdate: '2024-01-15T12:15:00Z',
    coverage: 'Global',
    resolution: 'Vector',
    updateFrequency: 'Real-time',
    dataPoints: 1293847,
    description: 'Open-source geographic database'
  },
  {
    id: 3,
    name: 'USGS Earthquake Data',
    type: 'Seismic Monitoring',
    status: 'active',
    lastUpdate: '2024-01-15T14:45:00Z',
    coverage: 'Global',
    resolution: 'Point data',
    updateFrequency: 'Real-time',
    dataPoints: 23847,
    description: 'Real-time earthquake monitoring and historical data'
  },
  {
    id: 4,
    name: 'NOAA Weather Data',
    type: 'Meteorological',
    status: 'maintenance',
    lastUpdate: '2024-01-15T08:00:00Z',
    coverage: 'Global',
    resolution: '1km',
    updateFrequency: 'Hourly',
    dataPoints: 5847392,
    description: 'Weather stations and atmospheric data'
  },
  {
    id: 5,
    name: 'Crowdsourced Reports',
    type: 'Community Data',
    status: 'active',
    lastUpdate: '2024-01-15T14:50:00Z',
    coverage: 'Variable',
    resolution: 'Point data',
    updateFrequency: 'Real-time',
    dataPoints: 8473,
    description: 'Community-submitted disaster reports and observations'
  }
];

function DataSources() {
  const { state, actions } = useApp();
  const [sources, setSources] = useState(dataSources);
  const [selectedSource, setSelectedSource] = useState(null);
  const [showAddModal, setShowAddModal] = useState(false);

  const getStatusIcon = (status) => {
    switch (status) {
      case 'active':
        return <CheckCircleIcon className="h-5 w-5 text-green-500" />;
      case 'maintenance':
        return <ClockIcon className="h-5 w-5 text-yellow-500" />;
      case 'error':
        return <XCircleIcon className="h-5 w-5 text-red-500" />;
      default:
        return <ClockIcon className="h-5 w-5 text-gray-500" />;
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'active':
        return 'bg-green-100 text-green-800';
      case 'maintenance':
        return 'bg-yellow-100 text-yellow-800';
      case 'error':
        return 'bg-red-100 text-red-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  const formatLastUpdate = (timestamp) => {
    const date = new Date(timestamp);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMins / 60);
    
    if (diffMins < 60) {
      return `${diffMins} minutes ago`;
    } else if (diffHours < 24) {
      return `${diffHours} hours ago`;
    } else {
      return date.toLocaleDateString();
    }
  };

  const refreshDataSource = async (sourceId) => {
    actions.addNotification({
      type: 'info',
      title: 'Data Refresh',
      message: 'Refreshing data source...'
    });
    
    // Simulate API call
    setTimeout(() => {
      setSources(prev => prev.map(source => 
        source.id === sourceId 
          ? { ...source, lastUpdate: new Date().toISOString() }
          : source
      ));
      
      actions.addNotification({
        type: 'success',
        title: 'Data Refreshed',
        message: 'Data source has been updated successfully'
      });
    }, 2000);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="md:flex md:items-center md:justify-between">
        <div className="flex-1 min-w-0">
          <h2 className="text-2xl font-bold leading-7 text-gray-900 sm:text-3xl sm:truncate">
            Data Sources
          </h2>
          <p className="mt-1 text-sm text-gray-500">
            Manage and monitor all data collection sources
          </p>
        </div>
        <div className="mt-4 flex md:mt-0 md:ml-4">
          <button
            onClick={() => setShowAddModal(true)}
            className="btn-primary"
          >
            Add Data Source
          </button>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <div className="bg-white p-6 rounded-lg shadow-custom">
          <div className="flex items-center">
            <CircleStackIcon className="h-8 w-8 text-blue-600" />
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Total Sources</p>
              <p className="text-2xl font-semibold text-gray-900">{sources.length}</p>
            </div>
          </div>
        </div>
        
        <div className="bg-white p-6 rounded-lg shadow-custom">
          <div className="flex items-center">
            <CheckCircleIcon className="h-8 w-8 text-green-600" />
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Active Sources</p>
              <p className="text-2xl font-semibold text-gray-900">
                {sources.filter(s => s.status === 'active').length}
              </p>
            </div>
          </div>
        </div>
        
        <div className="bg-white p-6 rounded-lg shadow-custom">
          <div className="flex items-center">
            <SignalIcon className="h-8 w-8 text-purple-600" />
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Data Points</p>
              <p className="text-2xl font-semibold text-gray-900">
                {sources.reduce((sum, s) => sum + s.dataPoints, 0).toLocaleString()}
              </p>
            </div>
          </div>
        </div>
        
        <div className="bg-white p-6 rounded-lg shadow-custom">
          <div className="flex items-center">
            <GlobeAltIcon className="h-8 w-8 text-indigo-600" />
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Global Coverage</p>
              <p className="text-2xl font-semibold text-gray-900">
                {sources.filter(s => s.coverage === 'Global').length}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Data Sources Table */}
      <div className="bg-white shadow-custom rounded-lg overflow-hidden">
        <div className="px-6 py-4 border-b border-gray-200">
          <h3 className="text-lg font-medium text-gray-900">Active Data Sources</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Source
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Type
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Status
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Last Update
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Data Points
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {sources.map((source) => (
                <tr key={source.id} className="hover:bg-gray-50">
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="flex items-center">
                      {source.type === 'Satellite Imagery' && <CloudIcon className="h-5 w-5 text-blue-500 mr-3" />}
                      {source.type === 'Geographic Data' && <GlobeAltIcon className="h-5 w-5 text-green-500 mr-3" />}
                      {source.type === 'Seismic Monitoring' && <SignalIcon className="h-5 w-5 text-red-500 mr-3" />}
                      {source.type === 'Meteorological' && <CloudIcon className="h-5 w-5 text-yellow-500 mr-3" />}
                      {source.type === 'Community Data' && <CircleStackIcon className="h-5 w-5 text-purple-500 mr-3" />}
                      <div>
                        <div className="text-sm font-medium text-gray-900">{source.name}</div>
                        <div className="text-sm text-gray-500">{source.description}</div>
                      </div>
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="text-sm text-gray-900">{source.type}</div>
                    <div className="text-sm text-gray-500">{source.coverage}</div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="flex items-center">
                      {getStatusIcon(source.status)}
                      <span className={`ml-2 inline-flex px-2 py-1 text-xs font-semibold rounded-full ${getStatusColor(source.status)}`}>
                        {source.status}
                      </span>
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                    {formatLastUpdate(source.lastUpdate)}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                    {source.dataPoints.toLocaleString()}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                    <button
                      onClick={() => refreshDataSource(source.id)}
                      className="text-primary-600 hover:text-primary-900 mr-4"
                    >
                      Refresh
                    </button>
                    <button
                      onClick={() => setSelectedSource(source)}
                      className="text-indigo-600 hover:text-indigo-900"
                    >
                      Details
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Data Source Details Modal */}
      {selectedSource && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 max-w-2xl w-full mx-4 max-h-screen overflow-y-auto">
            <div className="flex justify-between items-start mb-4">
              <h3 className="text-lg font-medium text-gray-900">{selectedSource.name}</h3>
              <button
                onClick={() => setSelectedSource(null)}
                className="text-gray-400 hover:text-gray-600"
              >
                ×
              </button>
            </div>
            
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700">Type</label>
                  <p className="text-sm text-gray-900">{selectedSource.type}</p>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700">Status</label>
                  <p className="text-sm text-gray-900">{selectedSource.status}</p>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700">Coverage</label>
                  <p className="text-sm text-gray-900">{selectedSource.coverage}</p>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700">Resolution</label>
                  <p className="text-sm text-gray-900">{selectedSource.resolution}</p>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700">Update Frequency</label>
                  <p className="text-sm text-gray-900">{selectedSource.updateFrequency}</p>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700">Data Points</label>
                  <p className="text-sm text-gray-900">{selectedSource.dataPoints.toLocaleString()}</p>
                </div>
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700">Description</label>
                <p className="text-sm text-gray-900">{selectedSource.description}</p>
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700">Last Update</label>
                <p className="text-sm text-gray-900">{new Date(selectedSource.lastUpdate).toLocaleString()}</p>
              </div>
            </div>
            
            <div className="mt-6 flex justify-end space-x-3">
              <button
                onClick={() => setSelectedSource(null)}
                className="btn-secondary"
              >
                Close
              </button>
              <button
                onClick={() => refreshDataSource(selectedSource.id)}
                className="btn-primary"
              >
                Refresh Data
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default DataSources;
