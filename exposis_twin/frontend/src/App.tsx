import React, { useEffect, useMemo } from 'react';
import { useTwinStore } from './store/twinStore';
import { TwinWebSocketClient } from './services/websocket';

export const App: React.FC = () => {
  const { snapshot, wsConnected, applySnapshot, setWsConnected } = useTwinStore();

  const wsClient = useMemo(() => {
    return new TwinWebSocketClient('ws://127.0.0.1:8765', {
      onSnapshot: (snap) => applySnapshot(snap),
      onStatusChange: (status) => setWsConnected(status),
    });
  }, [applySnapshot, setWsConnected]);

  useEffect(() => {
    wsClient.connect();
    return () => {
      wsClient.disconnect();
    };
  }, [wsClient]);

  const source = snapshot?.source ?? 'SIMULATION';
  const risk = snapshot?.risk ?? 'NORMAL';

  return (
    <div style={{ width: '100vw', height: '100vh', display: 'flex', flexDirection: 'column', backgroundColor: '#0b0f19', color: '#f3f4f6' }}>
      {/* Top Banner / Permanent Mode Badge */}
      <header style={{ padding: '8px 16px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid #1f2937', backgroundColor: '#111827' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <span style={{ fontWeight: 'bold', fontSize: '1.1rem', letterSpacing: '0.05em' }}>EXPOSIS 2026</span>
          <span style={{ fontSize: '0.85rem', color: '#9ca3af' }}>GEMELO DIGITAL GLP-IoT</span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          {/* Permanent Source Badge */}
          {source === 'SIMULATION' ? (
            <span style={{ backgroundColor: '#374151', color: '#60a5fa', padding: '4px 10px', borderRadius: '4px', fontSize: '0.75rem', fontWeight: 'bold', letterSpacing: '0.05em', border: '1px solid #3b82f6' }}>
              MODO DEMOSTRACIÓN — DATOS SINTÉTICOS
            </span>
          ) : (
            <span style={{ backgroundColor: '#064e3b', color: '#34d399', padding: '4px 10px', borderRadius: '4px', fontSize: '0.75rem', fontWeight: 'bold', letterSpacing: '0.05em', border: '1px solid #059669' }}>
              LIVE — ESP32-01
            </span>
          )}

          {/* WebSocket Connection indicator */}
          <span style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.75rem', color: wsConnected ? '#34d399' : '#f87171' }}>
            <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: wsConnected ? '#34d399' : '#f87171' }} />
            {wsConnected ? 'GATEWAY CONECTADO' : 'GATEWAY DESCONECTADO'}
          </span>
        </div>
      </header>

      {/* Main Content Area */}
      <main style={{ flex: 1, position: 'relative', overflow: 'hidden' }}>
        <div id="twin-view-container" style={{ width: '100%', height: '100%', display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <p style={{ color: '#6b7280', fontSize: '1rem' }}>
            Estado: <strong style={{ color: risk === 'ALERT' ? '#ef4444' : risk === 'WARNING' ? '#f59e0b' : '#10b981' }}>{risk}</strong> | Dispositivo: {snapshot?.deviceId ?? 'N/A'}
          </p>
        </div>
      </main>
    </div>
  );
};

export default App;
