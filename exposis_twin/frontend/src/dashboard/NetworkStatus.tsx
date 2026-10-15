import React from 'react';
import { TwinSnapshot } from '../types/twin';

interface NetworkStatusProps {
  snapshot: TwinSnapshot | null;
}

export const NetworkStatus: React.FC<NetworkStatusProps> = ({ snapshot }) => {
  const net = snapshot?.network;
  const condition = snapshot?.networkCondition ?? 'B1';
  const ageMs = snapshot?.observability.lastTelemetryAgeMs ?? 0;
  const isFresh = snapshot?.telemetryFresh ?? true;

  const isB2 = condition === 'B2';
  const isB3 = condition === 'B3';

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
        <span style={{ fontSize: '12px', fontWeight: 'bold', color: '#f8fafc' }}>
          Condición de Red Experimental: {condition}
        </span>
        <span
          style={{
            fontSize: '10px',
            padding: '2px 6px',
            borderRadius: '4px',
            backgroundColor: isB3 ? 'rgba(239, 68, 68, 0.2)' : isB2 ? 'rgba(245, 158, 11, 0.2)' : 'rgba(16, 185, 129, 0.2)',
            color: isB3 ? '#f87171' : isB2 ? '#fbbf24' : '#34d399',
            fontWeight: 'bold',
          }}
        >
          {condition === 'B1' ? 'B1 — IDEAL' : condition === 'B2' ? 'B2 — DEGRADADA' : 'B3 — CORTE'}
        </span>
      </div>

      {/* Network Metrics Box */}
      <div
        style={{
          backgroundColor: '#0f172a',
          padding: '10px',
          borderRadius: '6px',
          display: 'flex',
          flexDirection: 'column',
          gap: '6px',
        }}
      >
        {isB2 && (
          <div
            style={{
              backgroundColor: 'rgba(245, 158, 11, 0.1)',
              border: '1px solid rgba(245, 158, 11, 0.3)',
              borderRadius: '4px',
              padding: '6px 8px',
              marginBottom: '4px',
            }}
          >
            <div style={{ fontSize: '10px', fontWeight: 'bold', color: '#fbbf24', letterSpacing: '0.05em' }}>
              PARÁMETROS DEMOSTRATIVOS
            </div>
            <div style={{ fontSize: '9px', color: '#cbd5e1' }}>
              Valores objetivo ilustrativos preconfigurados para la feria científica
            </div>
          </div>
        )}

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '8px', textAlign: 'center' }}>
          <div>
            <div style={{ fontSize: '9px', color: '#94a3b8' }}>Delay Target</div>
            <div style={{ fontSize: '13px', fontWeight: 'bold', color: '#f8fafc' }}>
              {net?.latencyTargetMs ? `${net.latencyTargetMs} ms` : '0 ms'}
            </div>
          </div>
          <div>
            <div style={{ fontSize: '9px', color: '#94a3b8' }}>Jitter Target</div>
            <div style={{ fontSize: '13px', fontWeight: 'bold', color: '#f8fafc' }}>
              {net?.jitterTargetMs ? `±${net.jitterTargetMs} ms` : '0 ms'}
            </div>
          </div>
          <div>
            <div style={{ fontSize: '9px', color: '#94a3b8' }}>Pérdida Target</div>
            <div style={{ fontSize: '13px', fontWeight: 'bold', color: '#f8fafc' }}>
              {net?.lossTargetPct ? `${net.lossTargetPct} %` : '0 %'}
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '10px', color: '#94a3b8', borderTop: '1px solid #1e293b', paddingTop: '6px', marginTop: '2px' }}>
          <span>Broker MQTT: <strong style={{ color: snapshot?.brokerConnected ? '#34d399' : '#f87171' }}>{snapshot?.brokerConnected ? 'CONECTADO (1884)' : 'DESCONECTADO'}</strong></span>
          <span>Antigüedad: <strong style={{ color: isFresh ? '#cbd5e1' : '#f87171' }}>{ageMs} ms</strong></span>
        </div>
      </div>
    </div>
  );
};
