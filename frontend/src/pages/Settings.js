import React, { useState } from 'react';
import { useApp } from '../contexts/AppContext';
import {
  CogIcon,
  BellIcon,
  ShieldCheckIcon,
  CircleStackIcon,
  GlobeAltIcon,
  UserCircleIcon
} from '@heroicons/react/24/outline';

function Settings() {
  const { state, actions } = useApp();
  const [settings, setSettings] = useState({
    notifications: {
      email: true,
      push: true,
      sms: false,
      alertThreshold: 'medium'
    },
    fairness: {
      autoAudit: true,
      auditFrequency: 'daily',
      biasThreshold: 0.15,
      requireApproval: true
    },
    data: {
      autoRefresh: true,
      refreshInterval: 30,
      dataRetention: 365,
      compressionEnabled: true
    },
    api: {
      timeout: 30,
      retryAttempts: 3,
      rateLimitRequests: 1000,
      rateLimitWindow: 3600
    },
    ui: {
      darkMode: state.darkMode,
      language: 'en',
      timezone: 'UTC',
      autoSave: true
    }
  });

  const [activeTab, setActiveTab] = useState('notifications');

  const handleSettingChange = (category, setting, value) => {
    setSettings(prev => ({
      ...prev,
      [category]: {
        ...prev[category],
        [setting]: value
      }
    }));
  };

  const saveSettings = () => {
    // Handle dark mode change
    if (settings.ui.darkMode !== state.darkMode) {
      actions.toggleDarkMode();
    }

    actions.addNotification({
      type: 'success',
      title: 'Settings Saved',
      message: 'Your settings have been updated successfully'
    });
  };

  const resetSettings = () => {
    actions.addNotification({
      type: 'warning',
      title: 'Settings Reset',
      message: 'Settings have been reset to default values'
    });
  };

  const tabs = [
    { id: 'notifications', name: 'Notifications', icon: BellIcon },
    { id: 'fairness', name: 'Fairness', icon: ShieldCheckIcon },
    { id: 'data', name: 'Data Management', icon: CircleStackIcon },
    { id: 'api', name: 'API Configuration', icon: CogIcon },
    { id: 'ui', name: 'User Interface', icon: UserCircleIcon }
  ];

  const SettingRow = ({ label, description, children }) => (
    <div className="py-4 border-b border-gray-200 last:border-b-0">
      <div className="flex items-center justify-between">
        <div className="flex-1">
          <h4 className="text-sm font-medium text-gray-900">{label}</h4>
          {description && (
            <p className="text-sm text-gray-500 mt-1">{description}</p>
          )}
        </div>
        <div className="ml-4">
          {children}
        </div>
      </div>
    </div>
  );

  const Toggle = ({ checked, onChange }) => (
    <button
      type="button"
      className={`${
        checked ? 'bg-primary-600' : 'bg-gray-200'
      } relative inline-flex h-6 w-11 flex-shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2`}
      onClick={() => onChange(!checked)}
    >
      <span
        className={`${
          checked ? 'translate-x-5' : 'translate-x-0'
        } pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow ring-0 transition duration-200 ease-in-out`}
      />
    </button>
  );

  const renderTabContent = () => {
    switch (activeTab) {
      case 'notifications':
        return (
          <div className="space-y-0">
            <SettingRow
              label="Email Notifications"
              description="Receive alerts via email"
            >
              <Toggle
                checked={settings.notifications.email}
                onChange={(value) => handleSettingChange('notifications', 'email', value)}
              />
            </SettingRow>
            
            <SettingRow
              label="Push Notifications"
              description="Browser push notifications"
            >
              <Toggle
                checked={settings.notifications.push}
                onChange={(value) => handleSettingChange('notifications', 'push', value)}
              />
            </SettingRow>
            
            <SettingRow
              label="SMS Alerts"
              description="Critical alerts via SMS"
            >
              <Toggle
                checked={settings.notifications.sms}
                onChange={(value) => handleSettingChange('notifications', 'sms', value)}
              />
            </SettingRow>
            
            <SettingRow
              label="Alert Threshold"
              description="Minimum severity for notifications"
            >
              <select
                value={settings.notifications.alertThreshold}
                onChange={(e) => handleSettingChange('notifications', 'alertThreshold', e.target.value)}
                className="form-select text-sm"
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="critical">Critical Only</option>
              </select>
            </SettingRow>
          </div>
        );

      case 'fairness':
        return (
          <div className="space-y-0">
            <SettingRow
              label="Automatic Fairness Audits"
              description="Run fairness audits automatically"
            >
              <Toggle
                checked={settings.fairness.autoAudit}
                onChange={(value) => handleSettingChange('fairness', 'autoAudit', value)}
              />
            </SettingRow>
            
            <SettingRow
              label="Audit Frequency"
              description="How often to run automatic audits"
            >
              <select
                value={settings.fairness.auditFrequency}
                onChange={(e) => handleSettingChange('fairness', 'auditFrequency', e.target.value)}
                className="form-select text-sm"
              >
                <option value="hourly">Hourly</option>
                <option value="daily">Daily</option>
                <option value="weekly">Weekly</option>
                <option value="monthly">Monthly</option>
              </select>
            </SettingRow>
            
            <SettingRow
              label="Bias Threshold"
              description="Maximum acceptable bias score"
            >
              <input
                type="number"
                min="0"
                max="1"
                step="0.01"
                value={settings.fairness.biasThreshold}
                onChange={(e) => handleSettingChange('fairness', 'biasThreshold', parseFloat(e.target.value))}
                className="form-input text-sm w-20"
              />
            </SettingRow>
            
            <SettingRow
              label="Require Approval"
              description="Require manual approval for model updates"
            >
              <Toggle
                checked={settings.fairness.requireApproval}
                onChange={(value) => handleSettingChange('fairness', 'requireApproval', value)}
              />
            </SettingRow>
          </div>
        );

      case 'data':
        return (
          <div className="space-y-0">
            <SettingRow
              label="Auto Refresh Data"
              description="Automatically refresh data sources"
            >
              <Toggle
                checked={settings.data.autoRefresh}
                onChange={(value) => handleSettingChange('data', 'autoRefresh', value)}
              />
            </SettingRow>
            
            <SettingRow
              label="Refresh Interval"
              description="Minutes between automatic refreshes"
            >
              <input
                type="number"
                min="1"
                max="1440"
                value={settings.data.refreshInterval}
                onChange={(e) => handleSettingChange('data', 'refreshInterval', parseInt(e.target.value))}
                className="form-input text-sm w-20"
              />
            </SettingRow>
            
            <SettingRow
              label="Data Retention"
              description="Days to keep historical data"
            >
              <input
                type="number"
                min="30"
                max="3650"
                value={settings.data.dataRetention}
                onChange={(e) => handleSettingChange('data', 'dataRetention', parseInt(e.target.value))}
                className="form-input text-sm w-20"
              />
            </SettingRow>
            
            <SettingRow
              label="Enable Compression"
              description="Compress historical data to save space"
            >
              <Toggle
                checked={settings.data.compressionEnabled}
                onChange={(value) => handleSettingChange('data', 'compressionEnabled', value)}
              />
            </SettingRow>
          </div>
        );

      case 'api':
        return (
          <div className="space-y-0">
            <SettingRow
              label="Request Timeout"
              description="Seconds before timing out API requests"
            >
              <input
                type="number"
                min="5"
                max="300"
                value={settings.api.timeout}
                onChange={(e) => handleSettingChange('api', 'timeout', parseInt(e.target.value))}
                className="form-input text-sm w-20"
              />
            </SettingRow>
            
            <SettingRow
              label="Retry Attempts"
              description="Number of retry attempts for failed requests"
            >
              <input
                type="number"
                min="0"
                max="10"
                value={settings.api.retryAttempts}
                onChange={(e) => handleSettingChange('api', 'retryAttempts', parseInt(e.target.value))}
                className="form-input text-sm w-20"
              />
            </SettingRow>
            
            <SettingRow
              label="Rate Limit Requests"
              description="Maximum requests per time window"
            >
              <input
                type="number"
                min="100"
                max="10000"
                value={settings.api.rateLimitRequests}
                onChange={(e) => handleSettingChange('api', 'rateLimitRequests', parseInt(e.target.value))}
                className="form-input text-sm w-24"
              />
            </SettingRow>
            
            <SettingRow
              label="Rate Limit Window"
              description="Time window in seconds for rate limiting"
            >
              <input
                type="number"
                min="60"
                max="86400"
                value={settings.api.rateLimitWindow}
                onChange={(e) => handleSettingChange('api', 'rateLimitWindow', parseInt(e.target.value))}
                className="form-input text-sm w-24"
              />
            </SettingRow>
          </div>
        );

      case 'ui':
        return (
          <div className="space-y-0">
            <SettingRow
              label="Dark Mode"
              description="Use dark theme for the interface"
            >
              <Toggle
                checked={settings.ui.darkMode}
                onChange={(value) => handleSettingChange('ui', 'darkMode', value)}
              />
            </SettingRow>
            
            <SettingRow
              label="Language"
              description="Interface language"
            >
              <select
                value={settings.ui.language}
                onChange={(e) => handleSettingChange('ui', 'language', e.target.value)}
                className="form-select text-sm"
              >
                <option value="en">English</option>
                <option value="es">Spanish</option>
                <option value="fr">French</option>
                <option value="de">German</option>
                <option value="ja">Japanese</option>
              </select>
            </SettingRow>
            
            <SettingRow
              label="Timezone"
              description="Display timezone for timestamps"
            >
              <select
                value={settings.ui.timezone}
                onChange={(e) => handleSettingChange('ui', 'timezone', e.target.value)}
                className="form-select text-sm"
              >
                <option value="UTC">UTC</option>
                <option value="America/New_York">Eastern Time</option>
                <option value="America/Chicago">Central Time</option>
                <option value="America/Denver">Mountain Time</option>
                <option value="America/Los_Angeles">Pacific Time</option>
                <option value="Europe/London">GMT</option>
                <option value="Asia/Tokyo">JST</option>
              </select>
            </SettingRow>
            
            <SettingRow
              label="Auto Save"
              description="Automatically save changes"
            >
              <Toggle
                checked={settings.ui.autoSave}
                onChange={(value) => handleSettingChange('ui', 'autoSave', value)}
              />
            </SettingRow>
          </div>
        );

      default:
        return null;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="md:flex md:items-center md:justify-between">
        <div className="flex-1 min-w-0">
          <h2 className="text-2xl font-bold leading-7 text-gray-900 sm:text-3xl sm:truncate">
            Settings
          </h2>
          <p className="mt-1 text-sm text-gray-500">
            Configure system preferences and behavior
          </p>
        </div>
        <div className="mt-4 flex space-x-3 md:mt-0 md:ml-4">
          <button
            onClick={resetSettings}
            className="btn-secondary"
          >
            Reset to Defaults
          </button>
          <button
            onClick={saveSettings}
            className="btn-primary"
          >
            Save Changes
          </button>
        </div>
      </div>

      {/* Settings Interface */}
      <div className="bg-white shadow-custom rounded-lg overflow-hidden">
        <div className="flex">
          {/* Sidebar */}
          <div className="w-1/4 bg-gray-50 border-r border-gray-200">
            <nav className="p-4 space-y-1">
              {tabs.map((tab) => {
                const Icon = tab.icon;
                return (
                  <button
                    key={tab.id}
                    onClick={() => setActiveTab(tab.id)}
                    className={`w-full flex items-center px-3 py-2 text-sm font-medium rounded-lg transition-colors ${
                      activeTab === tab.id
                        ? 'bg-primary-100 text-primary-700 border-r-2 border-primary-600'
                        : 'text-gray-700 hover:bg-gray-100'
                    }`}
                  >
                    <Icon className="h-5 w-5 mr-3" />
                    {tab.name}
                  </button>
                );
              })}
            </nav>
          </div>

          {/* Content */}
          <div className="flex-1 p-6">
            <div className="max-w-2xl">
              <h3 className="text-lg font-medium text-gray-900 mb-6">
                {tabs.find(tab => tab.id === activeTab)?.name}
              </h3>
              
              {renderTabContent()}
            </div>
          </div>
        </div>
      </div>

      {/* System Information */}
      <div className="bg-white shadow-custom rounded-lg p-6">
        <h3 className="text-lg font-medium text-gray-900 mb-4">System Information</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <div>
            <p className="text-sm font-medium text-gray-500">Version</p>
            <p className="text-lg font-semibold text-gray-900">v2.1.0</p>
          </div>
          <div>
            <p className="text-sm font-medium text-gray-500">Build</p>
            <p className="text-lg font-semibold text-gray-900">#1247</p>
          </div>
          <div>
            <p className="text-sm font-medium text-gray-500">Environment</p>
            <p className="text-lg font-semibold text-gray-900">Production</p>
          </div>
          <div>
            <p className="text-sm font-medium text-gray-500">Last Update</p>
            <p className="text-lg font-semibold text-gray-900">Jan 15, 2024</p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Settings;
