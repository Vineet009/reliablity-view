import React from 'react';
import './ReliabilityGauge.css';

interface ReliabilityGaugeProps {
  value: number;
  size?: 'small' | 'medium' | 'large';
  showLabel?: boolean;
}

const ReliabilityGauge: React.FC<ReliabilityGaugeProps> = ({ 
  value, 
  size = 'medium',
  showLabel = false 
}) => {
  const getColor = (val: number) => {
    if (val >= 99.5) return '#10b981'; // Green
    if (val >= 98.0) return '#f59e0b'; // Yellow
    return '#ef4444'; // Red
  };

  const degree = (value / 100) * 360;
  const color = getColor(value);

  const sizeClass = `gauge-${size}`;

  return (
    <div className={`reliability-gauge ${sizeClass}`}>
      <div 
        className="gauge-circle"
        style={{
          background: `conic-gradient(${color} 0deg, ${color} ${degree}deg, #e5e7eb ${degree}deg, #e5e7eb 360deg)`
        }}
      >
        <div className="gauge-inner">
          <span className="gauge-value" style={{ color }}>{value.toFixed(2)}%</span>
          {showLabel && <span className="gauge-label">Reliability</span>}
        </div>
      </div>
    </div>
  );
};

export default ReliabilityGauge;
