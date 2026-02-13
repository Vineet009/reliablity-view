import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { fetchProjectDetail, fetchProjectCUJs } from '../../services/api';
import ReliabilityGauge from '../shared/ReliabilityGauge';
import CUJCard from './CUJCard';
import ActionItems from './ActionItems';
import LoadingSpinner from '../shared/LoadingSpinner';
import './ProjectDetail.css';

interface CUJ {
  id: number;
  name: string;
  reliability: number;
  status: string;
  total_slos: number;
  error_budget_remaining: number;
}

interface ProjectData {
  id: number;
  name: string;
  description: string;
  reliability: number;
  status: string;
  total_cujs: number;
  error_budget_remaining: number;
  cujs: CUJ[];
}

const ProjectDetail: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();
  const [data, setData] = useState<ProjectData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    loadData();
  }, [projectId]);

  const loadData = async () => {
    try {
      setLoading(true);
      const result = await fetchProjectDetail(Number(projectId));
      setData(result);
      setError(null);
    } catch (err) {
      setError('Failed to load project data');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <LoadingSpinner />;
  if (error) return <div className="error">{error}</div>;
  if (!data) return <div>No data available</div>;

  return (
    <div className="project-detail">
      <button className="back-button" onClick={() => navigate('/')}>
        ← Back to Department
      </button>

      <div className="reliability-section">
        <h2>{data.name}</h2>
        {data.description && <p className="description">{data.description}</p>}
        
        <ReliabilityGauge 
          value={data.reliability} 
          size="large"
          showLabel={true}
        />
        
        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-value">{data.total_cujs}</div>
            <div className="stat-label">Total CUJs</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{data.error_budget_remaining}%</div>
            <div className="stat-label">Error Budget Left</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{data.cujs.reduce((acc, cuj) => acc + cuj.total_slos, 0)}</div>
            <div className="stat-label">Total SLOs</div>
          </div>
        </div>
      </div>

      <ActionItems level="project" entityId={data.id} />

      <div className="cujs-section">
        <h2>Critical User Journeys</h2>
        <div className="cujs-grid">
          {data.cujs.map(cuj => (
            <CUJCard
              key={cuj.id}
              cuj={cuj}
              onClick={() => navigate(`/cuj/${cuj.id}`)}
            />
          ))}
        </div>
      </div>
    </div>
  );
};

export default ProjectDetail;
