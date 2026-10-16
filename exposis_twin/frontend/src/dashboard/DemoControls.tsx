import React from 'react';
import { TwinSnapshot } from '../types/twin';
import { TwinWebSocketClient } from '../services/websocket';

interface DemoControlsProps {
  snapshot: TwinSnapshot | null;
  wsClient: TwinWebSocketClient;
}

export const DemoControls: React.FC<DemoControlsProps> = ({ snapshot, wsClient }) => {
  const isLive = snapshot?.source === 'LIVE';
  const currentScenario = snapshot?.risk ?? 'NORMAL';
  const currentNetwork = snapshot?.networkCondition ?? 'B1';
  const currentArch = snapshot?.architecture ?? 'A2_EDGE';

  return (
    <div
      style={{
        backgroundColor: '#111827',
        border: '1px solid #1f2937',
        borderRadius: '8px',
        padding: '12px 14px',
        display: 'flex',
        flexDirection: 'column',
        gap: '10px',
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span style={{ fontSize: '12px', fontWeight: 'bold', color: '#f8fafc' }}>
          Controles de Demostración Feria
        </span>
        <button
          onClick={() => wsClient.sendControl('reset')}
          style={{
            backgroundColor: '#374151',
            color: '#e5e7eb',
            border: 'none',
            borderRadius: '4px',
            padding: '3px 8px',
            fontSize: '10px',
            cursor: 'pointer',
          }}
        >
          Restablecer
        </button>
      </div>

      {/* Selector de Modo: Simulación vs Hardware Real */}
      <div>
        <div style={{ fontSize: '10px', color: '#94a3b8', marginBottom: '4px', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
          Fuente de Telemetría
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
          <button
            onClick={() => wsClient.sendControl('setMode', 'SIMULATION')}
            style={{
              backgroundColor: !isLive ? '#2563eb' : '#1f2937',
              color: !isLive ? '#ffffff' : '#94a3b8',
              border: !isLive ? '1px solid #3b82f6' : '1px solid #374151',
              borderRadius: '4px',
              padding: '6px 4px',
              fontSize: '10px',
              fontWeight: 'bold',
              cursor: 'pointer',
            }}
          >
            SIMULACIÓN (Feria)
          </button>
          <button
            onClick={() => wsClient.sendControl('setMode', 'LIVE')}
            style={{
              backgroundColor: isLive ? '#059669' : '#1f2937',
              color: isLive ? '#ffffff' : '#94a3b8',
              border: isLive ? '1px solid #10b981' : '1px solid #374151',
              borderRadius: '4px',
              padding: '6px 4px',
              fontSize: '10px',
              fontWeight: 'bold',
              cursor: 'pointer',
              boxShadow: isLive ? '0 0 8px rgba(16, 185, 129, 0.4)' : 'none',
            }}
          >
            ● LIVE — ESP32-01
          </button>
        </div>
      </div>

      {isLive && (
        <div
          style={{
            backgroundColor: 'rgba(239, 68, 68, 0.1)',
            border: '1px solid rgba(239, 68, 68, 0.3)',
            borderRadius: '4px',
            padding: '6px 8px',
            fontSize: '10px',
            color: '#f87171',
            fontWeight: 'bold',
          }}
        >
          🔒 Controles de simulación deshabilitados en modo LIVE
        </div>
      )}

      {/* Escenarios de Riesgo */}
      <div>
        <div style={{ fontSize: '10px', color: '#94a3b8', marginBottom: '4px', textTransform: 'uppercase' }}>
          Escenario de Riesgo GLP
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '6px' }}>
          <button
            disabled={isLive}
            onClick={() => wsClient.sendControl('setScenario', 'NORMAL')}
            style={{
              backgroundColor: currentScenario === 'NORMAL' ? '#059669' : '#1f2937',
              color: currentScenario === 'NORMAL' ? '#ffffff' : '#94a3b8',
              border: currentScenario === 'NORMAL' ? '1px solid #10b981' : '1px solid #374151',
              borderRadius: '4px',
              padding: '6px 4px',
              fontSize: '11px',
              fontWeight: 'bold',
              cursor: isLive ? 'not-allowed' : 'pointer',
              opacity: isLive ? 0.4 : 1.0,
            }}
          >
            NORMAL
          </button>
          <button
            disabled={isLive}
            onClick={() => wsClient.sendControl('setScenario', 'WARNING')}
            style={{
              backgroundColor: currentScenario === 'WARNING' ? '#d97706' : '#1f2937',
              color: currentScenario === 'WARNING' ? '#ffffff' : '#94a3b8',
              border: currentScenario === 'WARNING' ? '1px solid #f59e0b' : '1px solid #374151',
              borderRadius: '4px',
              padding: '6px 4px',
              fontSize: '11px',
              fontWeight: 'bold',
              cursor: isLive ? 'not-allowed' : 'pointer',
              opacity: isLive ? 0.4 : 1.0,
            }}
          >
            PRECAUCIÓN
          </button>
          <button
            disabled={isLive}
            onClick={() => wsClient.sendControl('setScenario', 'ALERT')}
            style={{
              backgroundColor: currentScenario === 'ALERT' ? '#dc2626' : '#1f2937',
              color: currentScenario === 'ALERT' ? '#ffffff' : '#94a3b8',
              border: currentScenario === 'ALERT' ? '1px solid #ef4444' : '1px solid #374151',
              borderRadius: '4px',
              padding: '6px 4px',
              fontSize: '11px',
              fontWeight: 'bold',
              cursor: isLive ? 'not-allowed' : 'pointer',
              opacity: isLive ? 0.4 : 1.0,
            }}
          >
            ALERTA
          </button>
        </div>
      </div>

      {/* Condición de Red */}
      <div>
        <div style={{ fontSize: '10px', color: '#94a3b8', marginBottom: '4px', textTransform: 'uppercase' }}>
          Red Experimental
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '6px' }}>
          {(['B1', 'B2', 'B3'] as const).map((net) => (
            <button
              key={net}
              disabled={isLive}
              onClick={() => wsClient.sendControl('setNetwork', net)}
              style={{
                backgroundColor: currentNetwork === net ? '#2563eb' : '#1f2937',
                color: currentNetwork === net ? '#ffffff' : '#94a3b8',
                border: currentNetwork === net ? '1px solid #3b82f6' : '1px solid #374151',
                borderRadius: '4px',
                padding: '6px 4px',
                fontSize: '11px',
                fontWeight: 'bold',
                cursor: isLive ? 'not-allowed' : 'pointer',
                opacity: isLive ? 0.4 : 1.0,
              }}
            >
              {net}
            </button>
          ))}
        </div>
      </div>

      {/* Arquitectura */}
      <div>
        <div style={{ fontSize: '10px', color: '#94a3b8', marginBottom: '4px', textTransform: 'uppercase' }}>
          Arquitectura
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
          <button
            disabled={isLive}
            onClick={() => wsClient.sendControl('setArchitecture', 'A1_CENTRALIZED')}
            style={{
              backgroundColor: currentArch === 'A1_CENTRALIZED' ? '#4f46e5' : '#1f2937',
              color: currentArch === 'A1_CENTRALIZED' ? '#ffffff' : '#94a3b8',
              border: currentArch === 'A1_CENTRALIZED' ? '1px solid #6366f1' : '1px solid #374151',
              borderRadius: '4px',
              padding: '6px 4px',
              fontSize: '10px',
              fontWeight: 'bold',
              cursor: isLive ? 'not-allowed' : 'pointer',
              opacity: isLive ? 0.4 : 1.0,
            }}
          >
            A1 (Centralizado)
          </button>
          <button
            disabled={isLive}
            onClick={() => wsClient.sendControl('setArchitecture', 'A2_EDGE')}
            style={{
              backgroundColor: currentArch === 'A2_EDGE' ? '#059669' : '#1f2937',
              color: currentArch === 'A2_EDGE' ? '#ffffff' : '#94a3b8',
              border: currentArch === 'A2_EDGE' ? '1px solid #10b981' : '1px solid #374151',
              borderRadius: '4px',
              padding: '6px 4px',
              fontSize: '10px',
              fontWeight: 'bold',
              cursor: isLive ? 'not-allowed' : 'pointer',
              opacity: isLive ? 0.4 : 1.0,
            }}
          >
            A2 (Edge Autónomo)
          </button>
        </div>
      </div>

      {/* Botón Secuencia Automática */}
      <button
        disabled={isLive}
        onClick={() => wsClient.sendControl('startDemo')}
        style={{
          marginTop: '4px',
          backgroundColor: '#3b82f6',
          color: '#ffffff',
          border: 'none',
          borderRadius: '6px',
          padding: '8px 12px',
          fontSize: '12px',
          fontWeight: 'bold',
          cursor: isLive ? 'not-allowed' : 'pointer',
          opacity: isLive ? 0.4 : 1.0,
          boxShadow: '0 2px 4px rgba(59, 130, 246, 0.3)',
        }}
      >
        ▶ Iniciar Secuencia Demo (~32s)
      </button>
    </div>
  );
};
