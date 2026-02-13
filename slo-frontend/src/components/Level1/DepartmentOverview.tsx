import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { fetchDepartmentReliability } from '../../services/api';
import ReliabilityGauge from '../shared/ReliabilityGauge';
import ProjectCard from './ProjectCard';
import ActionItems from './ActionItems';
import LoadingSpinner from '../shared/LoadingSpinner';
import './DepartmentOverview.css';

interface Project {
  id: number;
  name: string;
  reliability: number;
  status: string;
  total_cujs: number;
  error_budget_remaining: number;
}

interface DepartmentData {
  reliability: number;
  total_projects: number;
  compliant_projects: number;
  at_risk_projects: number;
  breached_projects: number;
  projects: Project[];
}

const DepartmentOverview: React.FC = () => {
  const [data, setData] = useState<DepartmentData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      const result = await fetchDepartmentReliability();
      setData(result);
      setError(null);
    } catch (err) {
      setError('Failed to load department data');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <LoadingSpinner />;
  if (error) return <div className="error">{error}</div>;
  if (!data) return <div>No data available</div>;

  return (
    <div className="department-overview">
      <div className="reliability-section">
        <h2>Department Reliability</h2>
        <ReliabilityGauge 
          value={data.reliability} 
          size="large"
          showLabel={true}
        />
        
        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-value">{data.total_projects}</div>
            <div className="stat-label">Total Projects</div>
          </div>
          <div className="stat-card compliant">
            <div className="stat-value">{data.compliant_projects}</div>
            <div className="stat-label">✅ Compliant</div>
          </div>
          <div className="stat-card at-risk">
            <div className="stat-value">{data.at_risk_projects}</div>
            <div className="stat-label">⚠️ At Risk</div>
          </div>
          <div className="stat-card breached">
            <div className="stat-value">{data.breached_projects}</div>
            <div className="stat-label">🔴 Breached</div>
          </div>
        </div>
      </div>

      <ActionItems level="department" />

      <div className="projects-section">
        <h2>All Projects</h2>
        <div className="projects-grid">
          {data.projects.map(project => (
            <ProjectCard
              key={project.id}
              project={project}
              onClick={() => navigate(`/project/${project.id}`)}
            />
          ))}
        </div>
      </div>
    </div>
  );
};

export default DepartmentOverview;
