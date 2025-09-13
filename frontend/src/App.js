import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout/Layout';
import Dashboard from './pages/Dashboard';
import DisasterMapSimple from './pages/DisasterMapSimple';
import MLPredictionMap from './pages/MLPredictionMap';
import FairnessAudit from './pages/FairnessAudit';
import DataSources from './pages/DataSources';
import MLDashboard from './pages/MLDashboard';
import Settings from './pages/Settings';
import { AppProvider } from './contexts/AppContext';

function App() {
  return (
    <AppProvider>
      <Router>
        <div className="App">
          <Layout>
            <Routes>
              <Route path="/" element={<Navigate to="/dashboard" replace />} />
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/map" element={<DisasterMapSimple />} />
              <Route path="/ml-map" element={<MLPredictionMap />} />
              <Route path="/fairness" element={<FairnessAudit />} />
              <Route path="/data" element={<DataSources />} />
              <Route path="/ml-dashboard" element={<MLDashboard />} />
              <Route path="/settings" element={<Settings />} />
            </Routes>
          </Layout>
        </div>
      </Router>
    </AppProvider>
  );
}

export default App;
