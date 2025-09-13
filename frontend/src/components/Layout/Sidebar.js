import React from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import {
  HomeIcon,
  MapIcon,
  ShieldCheckIcon,
  CircleStackIcon,
  CogIcon,
  BeakerIcon,
  ExclamationTriangleIcon,
  BoltIcon
} from '@heroicons/react/24/outline';

const navigation = [
  {
    name: 'Dashboard',
    href: '/dashboard',
    icon: HomeIcon,
    description: 'Overview and key metrics'
  },
  {
    name: 'Disaster Map',
    href: '/map',
    icon: MapIcon,
    description: 'Interactive disaster visualization'
  },
  {
    name: 'AI Prediction Map',
    href: '/ml-map',
    icon: BoltIcon,
    description: 'ML-powered risk predictions'
  },
  {
    name: 'ML Dashboard',
    href: '/ml-dashboard',
    icon: BeakerIcon,
    description: 'AI predictions and bias analysis'
  },
  {
    name: 'Fairness Audit',
    href: '/fairness',
    icon: ShieldCheckIcon,
    description: 'AI fairness monitoring'
  },
  {
    name: 'Data Sources',
    href: '/data',
    icon: CircleStackIcon,
    description: 'Manage data collection'
  },
  {
    name: 'Settings',
    href: '/settings',
    icon: CogIcon,
    description: 'System configuration'
  }
];

function Sidebar() {
  const location = useLocation();

  return (
    <div className="flex h-full flex-col bg-white shadow-lg">
      {/* Logo and title */}
      <div className="flex h-16 items-center justify-center border-b border-gray-200 px-6">
        <div className="flex items-center space-x-2">
          <ExclamationTriangleIcon className="h-8 w-8 text-primary-600" />
          <div>
            <h1 className="text-lg font-bold text-gray-900">Fair Maps</h1>
            <p className="text-xs text-gray-500">Disaster Response</p>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 space-y-1 p-4">
        {navigation.map((item) => {
          const isActive = location.pathname === item.href;
          return (
            <NavLink
              key={item.name}
              to={item.href}
              className={({ isActive }) =>
                `group flex items-center rounded-lg px-3 py-2 text-sm font-medium transition-colors duration-200 ${
                  isActive
                    ? 'bg-primary-100 text-primary-700 border-r-2 border-primary-600'
                    : 'text-gray-700 hover:bg-gray-100 hover:text-gray-900'
                }`
              }
            >
              <item.icon
                className={`mr-3 h-5 w-5 flex-shrink-0 ${
                  isActive ? 'text-primary-500' : 'text-gray-400 group-hover:text-gray-500'
                }`}
                aria-hidden="true"
              />
              <div className="flex-1">
                <div className="font-medium">{item.name}</div>
                <div className="text-xs text-gray-500 mt-0.5">{item.description}</div>
              </div>
            </NavLink>
          );
        })}
      </nav>

      {/* System status */}
      <div className="border-t border-gray-200 p-4">
        <div className="rounded-lg bg-green-50 p-3">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="h-2 w-2 rounded-full bg-green-400"></div>
            </div>
            <div className="ml-3">
              <p className="text-sm font-medium text-green-800">System Online</p>
              <p className="text-xs text-green-600">All services operational</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Sidebar;
