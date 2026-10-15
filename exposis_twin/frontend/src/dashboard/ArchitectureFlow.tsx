import React from 'react';
import { ArchitectureMode, NetworkCondition } from '../types/twin';

interface ArchitectureFlowProps {
  architecture: ArchitectureMode;
  networkCondition: NetworkCondition;
  logicalMitigation: boolean;
}

export const ArchitectureFlow: React.FC<ArchitectureFlowProps> = ({
  architecture,
  networkCondition,
  logicalMitigation: _logicalMitigation,
}) => {
  const isA1 = architecture === 'A1_CENTRALIZED' || architecture === 'A1_HYBRID';
  const isOutage = networkCondition === 'B3';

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
          Flujo de Decisión: {isA1 ? 'A1 — Centralizado' : 'A2 — Edge Autónomo'}
        </span>
        <span
          style={{
            fontSize: '10px',
            padding: '2px 6px',
            borderRadius: '4px',
            backgroundColor: isA1 ? 'rgba(96, 165, 250, 0.15)' : 'rgba(52, 211, 153, 0.15)',
            color: isA1 ? '#60a5fa' : '#34d399',
            fontWeight: 'bold',
          }}
        >
          {architecture}
        </span>
      </div>

      {/* Visual Pipeline Schematic */}
      <div
        style={{
          backgroundColor: '#0f172a',
          padding: '10px',
          borderRadius: '6px',
          display: 'flex',
          flexDirection: 'column',
          gap: '6px',
          fontSize: '11px',
        }}
      >
        {isA1 ? (
          <>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#94a3b8' }}>
              <span>📡 Sensor Node</span>
              <span>→</span>
              <span style={{ color: isOutage ? '#f87171' : '#60a5fa' }}>EMQX Broker</span>
              <span>→</span>
              <span style={{ color: isOutage ? '#f87171' : '#60a5fa' }}>Decision Service A1</span>
              <span>→</span>
              <span>⚡ Actuador</span>
            </div>
            {isOutage && (
              <div
                style={{
                  color: '#f87171',
                  backgroundColor: 'rgba(239, 68, 68, 0.15)',
                  padding: '4px 8px',
                  borderRadius: '4px',
                  fontWeight: 'bold',
                  fontSize: '10px',
                }}
              >
                ⚠️ RUTA CENTRALIZADA INTERRUMPIDA: Ante pérdida de red (B3), el servicio central no puede enviar órdenes de mitigación.
              </div>
            )}
          </>
        ) : (
          <>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#94a3b8' }}>
              <span>📡 Sensor Node</span>
              <span>→</span>
              <span style={{ color: '#34d399', fontWeight: 'bold' }}>Regla Local Edge (FSM)</span>
              <span>→</span>
              <span style={{ color: '#34d399', fontWeight: 'bold' }}>⚡ Extractor Local</span>
            </div>
            <div style={{ fontSize: '10px', color: '#64748b' }}>
              ↳ Supervisión Pasiva MQTT hacia EMQX (solo telemetría, no control de decisión)
            </div>
            {isOutage && (
              <div
                style={{
                  color: '#34d399',
                  backgroundColor: 'rgba(52, 211, 153, 0.15)',
                  padding: '4px 8px',
                  borderRadius: '4px',
                  fontWeight: 'bold',
                  fontSize: '10px',
                }}
              >
                ✓ CONTINUIDAD AUTÓNOMA LOCAL: La mitigación opera localmente sin depender de la conectividad de red (B3).
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
};
