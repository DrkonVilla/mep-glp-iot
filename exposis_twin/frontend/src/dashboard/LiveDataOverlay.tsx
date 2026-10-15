import React from 'react';
import { TwinSnapshot } from '../types/twin';

interface LiveDataOverlayProps {
  snapshot: TwinSnapshot | null;
  wsConnected: boolean;
}

export const LiveDataOverlay: React.FC<LiveDataOverlayProps> = ({ snapshot, wsConnected }) => {
  if (!wsConnected) {
    return (
      <div
        style={{
          position: 'absolute',
          top: '12px',
          left: '50%',
          transform: 'translateX(-50%)',
          backgroundColor: 'rgba(239, 68, 68, 0.95)',
          color: '#ffffff',
          padding: '8px 20px',
          borderRadius: '6px',
          fontSize: '12px',
          fontWeight: 'bold',
          boxShadow: '0 4px 12px rgba(0,0,0,0.5)',
          zIndex: 1000,
          border: '1px solid #ef4444',
          textAlign: 'center',
        }}
      >
        ⚠️ CONEXIÓN CON GATEWAY PERDIDA — Reintentando comunicación automáticamente...
      </div>
    );
  }

  const isLive = snapshot?.source === 'LIVE';
  const isStale = snapshot ? !snapshot.telemetryFresh : false;
  const isUnobservable = snapshot ? !snapshot.observability.localStateObservable : false;

  if (isLive && (isStale || isUnobservable)) {
    return (
      <div
        style={{
          position: 'absolute',
          top: '12px',
          left: '50%',
          transform: 'translateX(-50%)',
          backgroundColor: 'rgba(245, 158, 11, 0.95)',
          color: '#0f172a',
          padding: '8px 20px',
          borderRadius: '6px',
          fontSize: '12px',
          fontWeight: 'bold',
          boxShadow: '0 4px 12px rgba(0,0,0,0.5)',
          zIndex: 1000,
          border: '1px solid #d97706',
          textAlign: 'center',
        }}
      >
        ⚠️ OBSERVABILIDAD LOCAL PERDIDA — El ESP32 no entrega telemetría reciente. Estado físico no observable.
      </div>
    );
  }

  return null;
};
