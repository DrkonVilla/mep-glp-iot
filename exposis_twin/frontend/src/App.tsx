import React, { useEffect, useMemo } from 'react';
import { useTwinStore } from './store/twinStore';
import { TwinWebSocketClient } from './services/websocket';
import { RestaurantScene, CAMERA_PRESETS } from './scene/RestaurantScene';
import { SystemStatus } from './dashboard/SystemStatus';
import { SensorCard } from './dashboard/SensorCard';
import { ArchitectureFlow } from './dashboard/ArchitectureFlow';
import { NetworkStatus } from './dashboard/NetworkStatus';
import { LiveDataOverlay } from './dashboard/LiveDataOverlay';
import { DemoControls } from './dashboard/DemoControls';

export const App: React.FC = () => {
  const { snapshot, wsConnected, cameraPreset, applySnapshot, setWsConnected, setCameraPreset } = useTwinStore();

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
    <div
      style={{
        width: '100vw',
        height: '100vh',
        display: 'flex',
        flexDirection: 'column',
        backgroundColor: '#090d16',
        color: '#f3f4f6',
        fontFamily: 'Inter, system-ui, -apple-system, sans-serif',
        overflow: 'hidden',
      }}
    >
      {/* Top Navigation & Status Header */}
      <header
        style={{
          height: '48px',
          padding: '0 20px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          borderBottom: '1px solid #1f2937',
          backgroundColor: '#0b1120',
          boxShadow: '0 2px 4px rgba(0,0,0,0.3)',
          zIndex: 10,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ width: '10px', height: '10px', borderRadius: '50%', backgroundColor: '#3b82f6' }} />
            <span style={{ fontWeight: 'bold', fontSize: '15px', letterSpacing: '0.04em', color: '#f8fafc' }}>
              EXPOSIS 2026
            </span>
          </div>
          <span style={{ color: '#475569' }}>|</span>
          <span style={{ fontSize: '13px', color: '#94a3b8' }}>
            GEMELO DIGITAL 3D — DETECCIÓN Y MITIGACIÓN GLP
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          {/* Mode Badge */}
          {source === 'SIMULATION' ? (
            <div
              style={{
                backgroundColor: 'rgba(59, 130, 246, 0.15)',
                color: '#60a5fa',
                padding: '5px 12px',
                borderRadius: '6px',
                fontSize: '11px',
                fontWeight: 'bold',
                letterSpacing: '0.04em',
                border: '1px solid rgba(59, 130, 246, 0.4)',
              }}
            >
              MODO DEMOSTRACIÓN — DATOS SINTÉTICOS
            </div>
          ) : (
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                background: 'linear-gradient(135deg, rgba(6, 78, 59, 0.95) 0%, rgba(5, 150, 105, 0.95) 100%)',
                color: '#ffffff',
                padding: '5px 14px',
                borderRadius: '6px',
                fontSize: '12px',
                fontWeight: 'bold',
                letterSpacing: '0.05em',
                border: '1.5px solid #34d399',
                boxShadow: '0 0 14px rgba(52, 211, 153, 0.5)',
              }}
            >
              <span
                style={{
                  width: '8px',
                  height: '8px',
                  borderRadius: '50%',
                  backgroundColor: '#34d399',
                  boxShadow: '0 0 8px #34d399',
                }}
              />
              ● LIVE — ESP32-01 (HARDWARE REAL)
            </div>
          )}

          {/* Gateway Status Pill */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '11px', color: wsConnected ? '#34d399' : '#f87171' }}>
            <span
              style={{
                width: '8px',
                height: '8px',
                borderRadius: '50%',
                backgroundColor: wsConnected ? '#34d399' : '#f87171',
                boxShadow: wsConnected ? '0 0 6px #34d399' : '0 0 6px #f87171',
              }}
            />
            {wsConnected ? 'GATEWAY WS:8765' : 'DESCONECTADO'}
          </div>
        </div>
      </header>

      {/* Main 16:9 Workspace Split */}
      <div style={{ flex: 1, display: 'flex', position: 'relative', overflow: 'hidden' }}>
        {/* Left: Interactive 3D Scene */}
        <div style={{ flex: 1, position: 'relative', height: '100%' }}>
          <LiveDataOverlay snapshot={snapshot} wsConnected={wsConnected} />
          <RestaurantScene snapshot={snapshot} cameraPreset={cameraPreset} />

          {/* Camera Preset Floating Selector */}
          <div
            style={{
              position: 'absolute',
              bottom: '16px',
              left: '16px',
              display: 'flex',
              gap: '6px',
              backgroundColor: 'rgba(15, 23, 42, 0.85)',
              padding: '4px 6px',
              borderRadius: '6px',
              border: '1px solid #334155',
              backdropFilter: 'blur(4px)',
              zIndex: 50,
            }}
          >
            <span style={{ fontSize: '11px', color: '#94a3b8', padding: '4px 6px', fontWeight: 'bold' }}>
              CÁMARA:
            </span>
            {CAMERA_PRESETS.map((preset) => (
              <button
                key={preset}
                onClick={() => setCameraPreset(preset)}
                style={{
                  backgroundColor: cameraPreset === preset ? '#3b82f6' : 'transparent',
                  color: cameraPreset === preset ? '#ffffff' : '#cbd5e1',
                  border: 'none',
                  borderRadius: '4px',
                  padding: '4px 10px',
                  fontSize: '11px',
                  fontWeight: 'bold',
                  cursor: 'pointer',
                  transition: 'background-color 0.15s ease',
                }}
              >
                {preset}
              </button>
            ))}
          </div>
        </div>

        {/* Right: Operational Telemetry & Control Dashboard */}
        <aside
          style={{
            width: '380px',
            backgroundColor: '#0c1222',
            borderLeft: '1px solid #1f2937',
            padding: '14px',
            display: 'flex',
            flexDirection: 'column',
            gap: '12px',
            overflowY: 'auto',
            zIndex: 10,
          }}
        >
          <SystemStatus snapshot={snapshot} wsConnected={wsConnected} />

          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <SensorCard
              sensorKey="mq2"
              title="Sensor MQ-2 (GLP / Humo)"
              reading={snapshot?.sensors.mq2}
              risk={risk}
            />
            <SensorCard
              sensorKey="mq5"
              title="Sensor MQ-5 (GLP / Gas Natural)"
              reading={snapshot?.sensors.mq5}
              risk={risk}
            />
          </div>

          <ArchitectureFlow
            architecture={snapshot?.architecture ?? 'A2_EDGE'}
            networkCondition={snapshot?.networkCondition ?? 'B1'}
            logicalMitigation={snapshot?.actuation.logicalMitigation ?? false}
          />

          <NetworkStatus snapshot={snapshot} />

          <DemoControls snapshot={snapshot} wsClient={wsClient} />
        </aside>
      </div>
    </div>
  );
};

export default App;
