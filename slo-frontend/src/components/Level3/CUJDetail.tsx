import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { fetchCUJDetail, fetchCUJSLOs } from '../../services/api';
import ReliabilityGauge from '../shared/ReliabilityGauge';
import SLOCard from './SLOCard';
import ActionItems from './ActionItems';
import LoadingSpinner from '../shared/LoadingSpinner';
import './CUJDetail.css';

interface SLO {
  id: number;
  name: string;
  type: string;
  target_percentage: number;
  current_sli: number;
  error_budget_remaining: number;
  error_budget_consumed: number;
  status: string;
  gcp_resource_name: string;
  gcp_resource_type: string;
}

interface CUJData {
  id: number;
  project_id: number;
  name: string;
  description: string;
  reliability: number;
  status: string;
  total_slos: number;
  error_budget_remaining: number;
  slos: SLO[];
}

const CUJDetail: React.FC = () => {
  const { cujId } = useParams<{ cujId: string }>();
  const [data, setData] = useState<CUJData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    loadData();
  }, [cujId]);

  const loadData = async () => {
    try {
      setLoading(true);
      const result = await fetchCUJDetail(Number(cujId));
      setData(result);
      setError(null);
    } catch (err) {
      setError('Failed to load CUJ data');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <LoadingSpinner />;
  if (error) return <div className="error">{error}</div>;
  if (!data) return <div>No data available</div>;

  return (
    <div className="cuj-detail">
      <button className="back-button" onClick={() => navigate(`/project/${data.project_id}`)}>
        ← Back to Project
      </button>

      <div className="reliability-section">
        <h2>{data.name}</h2>
        {data.description && <p className="description">{data.description}</p>}
        
        <ReliabilityGauge 
          value={data.reliability} 
          size="large"
          showLabel={true}
        />
      </div>

      <ActionItems level="cuj" entityId={data.id} />

      <div className="slos-section">
        <h2>Service Level Objectives</h2>
        <div className="slos-grid">
          {data.slos.map(slo => (
            <SLOCard key={slo.id} slo={slo} />
          ))}
        </div>
      </div>
    </div>
  );
};

export default CUJDetail;
