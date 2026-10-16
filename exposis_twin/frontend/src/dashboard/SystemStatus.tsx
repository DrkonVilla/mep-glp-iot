import React from 'react';
import { TwinSnapshot } from '../types/twin';

interface SystemStatusProps {
  snapshot: TwinSnapshot | null;
  wsConnected: boolean;
}

export const SystemStatus: React.FC<SystemStatusProps> = ({ snapshot, wsConnected: _wsConnected }) => {
  const source = snapshot?.source ?? 'SIMULATION';
  const risk = snapshot?.risk ?? 'NORMAL';
  const deviceId = snapshot?.deviceId ?? 'demo-twin-01';
  const arch = snapshot?.architecture ?? 'A2_EDGE';

  const riskColor = risk === 'ALERT' ? '#ef4444' : risk === 'WARNING' ? '#f59e0b' : '#10b981';
  const riskBg = risk === 'ALERT' ? 'rgba(239, 68, 68, 0.15)' : risk === 'WARNING' ? 'rgba(245, 158, 11, 0.15)' : 'rgba(16, 185, 129, 0.15)';

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
      {/* Top Identity & Status Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        {source === 'SIMULATION' ? (
          <div
            style={{
              backgroundColor: '#1e293b',
              color: '#60a5fa',
              padding: '6px 12px',
              borderRadius: '6px',
              fontSize: '12px',
              fontWeight: 'bold',
              letterSpacing: '0.05em',
              border: '1px solid #3b82f6',
            }}
          >
            MODO DEMOSTRACIÓN — DATOS SINTÉTICOS
          </div>
        ) : (
          <div
            style={{
              background: 'linear-gradient(135deg, #064e3b 0%, #059669 100%)',
              color: '#ffffff',
              padding: '6px 14px',
              borderRadius: '6px',
              fontSize: '12px',
              fontWeight: 'bold',
              letterSpacing: '0.05em',
              border: '1.5px solid #34d399',
              boxShadow: '0 0 12px rgba(52, 211, 153, 0.4)',
            }}
          >
            ● LIVE — ESP32-01 (HARDWARE REAL)
          </div>
        )}

        <div style={{ fontSize: '11px', color: '#94a3b8' }}>
          Dispositivo: <strong style={{ color: '#f8fafc' }}>{deviceId}</strong> | Modo:{' '}
          <strong style={{ color: '#f8fafc' }}>{arch}</strong>
        </div>
      </div>

      {/* Dominant Risk State Card */}
      <div
        style={{
          backgroundColor: riskBg,
          border: `1px solid ${riskColor}`,
          borderRadius: '8px',
          padding: '12px 16px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <div>
          <div style={{ fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.08em', color: '#94a3b8' }}>
            Nivel de Riesgo Operacional
          </div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: riskColor, marginTop: '2px' }}>
            {risk}
          </div>
          <div style={{ fontSize: '10px', color: '#cbd5e1', marginTop: '2px', fontStyle: 'italic' }}>
            Umbrales provisionales pre-piloto
          </div>
        </div>

        {/* Physical vs Logical Actuation Status */}
        <div style={{ textAlign: 'right', display: 'flex', flexDirection: 'column', gap: '4px' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8' }}>
            Mitigación Lógica:{' '}
            <strong style={{ color: snapshot?.actuation.logicalMitigation ? '#60a5fa' : '#64748b' }}>
              {snapshot?.actuation.logicalMitigation ? 'ACTIVADA' : 'INACTIVA'}
            </strong>
          </div>
          <div
            style={{
              fontSize: '10px',
              color: '#facc15',
              backgroundColor: 'rgba(250, 204, 21, 0.1)',
              padding: '2px 6px',
              borderRadius: '4px',
              border: '1px solid rgba(250, 204, 21, 0.3)',
            }}
          >
            CONFIRMACIÓN FÍSICA: <strong>N/D</strong>
          </div>
        </div>
      </div>
    </div>
  );
};
