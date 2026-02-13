import React from 'react';
import { BrowserRouter as Router, Routes, Route, useNavigate } from 'react-router-dom';
import DepartmentOverview from './components/Level1/DepartmentOverview';
import ProjectDetail from './components/Level2/ProjectDetail';
import CUJDetail from './components/Level3/CUJDetail';
import './App.css';

function App() {
  return (
    <Router>
      <div className="app">
        <header className="app-header">
          <h1>🎯 SLO Monitoring Dashboard</h1>
          <p className="subtitle">Department Reliability Overview</p>
        </header>
        
        <main className="app-main">
          <Routes>
            <Route path="/" element={<DepartmentOverview />} />
            <Route path="/project/:projectId" element={<ProjectDetail />} />
            <Route path="/cuj/:cujId" element={<CUJDetail />} />
          </Routes>
        </main>
        
        <footer className="app-footer">
          <p>SLO Monitoring System v1.0 | Engineering Reliability Team</p>
        </footer>
      </div>
    </Router>
  );
}

export default App;
