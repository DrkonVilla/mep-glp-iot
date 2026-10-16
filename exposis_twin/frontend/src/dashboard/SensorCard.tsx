import React from 'react';
import { RiskLevel, SensorReading } from '../types/twin';

interface SensorCardProps {
  sensorKey: 'mq2' | 'mq5';
  title: string;
  reading?: SensorReading;
  risk: RiskLevel;
}

export const SensorCard: React.FC<SensorCardProps> = ({ sensorKey: _sensorKey, title, reading, risk }) => {
  const raw = reading?.raw ?? 0;
  const baseline = reading?.baseline ?? 0;
  const delta = reading?.delta ?? 0;

  const deltaColor =
    delta >= 400 ? '#ef4444' : delta >= 150 ? '#f59e0b' : '#10b981';

  return (
    <div
      style={{
        backgroundColor: '#111827',
        border: '1px solid #1f2937',
        borderRadius: '8px',
        padding: '12px 14px',
        display: 'flex',
        flexDirection: 'column',
        gap: '8px',
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span style={{ fontSize: '12px', fontWeight: 'bold', color: '#f8fafc' }}>{title}</span>
        <span
          style={{
            fontSize: '10px',
            padding: '2px 6px',
            borderRadius: '4px',
            backgroundColor: `${deltaColor}20`,
            color: deltaColor,
            fontWeight: 'bold',
          }}
        >
          {risk}
        </span>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '8px', marginTop: '4px' }}>
        {/* Raw ADC */}
        <div style={{ backgroundColor: '#1e293b', padding: '8px', borderRadius: '6px', textAlign: 'center' }}>
          <div style={{ fontSize: '10px', color: '#94a3b8', textTransform: 'uppercase' }}>Crudo ADC</div>
          <div style={{ fontSize: '18px', fontWeight: 'bold', color: '#f8fafc', marginTop: '2px' }}>
            {raw}
          </div>
        </div>

        {/* Baseline ADC */}
        <div style={{ backgroundColor: '#1e293b', padding: '8px', borderRadius: '6px', textAlign: 'center' }}>
          <div style={{ fontSize: '10px', color: '#94a3b8', textTransform: 'uppercase' }}>Línea Base</div>
          <div style={{ fontSize: '18px', fontWeight: 'bold', color: '#cbd5e1', marginTop: '2px' }}>
            {baseline.toFixed(0)}
          </div>
        </div>

        {/* Delta ADC */}
        <div style={{ backgroundColor: '#1e293b', padding: '8px', borderRadius: '6px', textAlign: 'center' }}>
          <div style={{ fontSize: '10px', color: '#94a3b8', textTransform: 'uppercase' }}>Delta Δ</div>
          <div style={{ fontSize: '18px', fontWeight: 'bold', color: deltaColor, marginTop: '2px' }}>
            {delta >= 0 ? `+${delta.toFixed(0)}` : delta.toFixed(0)}
          </div>
        </div>
      </div>
    </div>
  );
};
