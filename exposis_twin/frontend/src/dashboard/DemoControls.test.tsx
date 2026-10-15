import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { DemoControls } from './DemoControls';
import { TwinWebSocketClient } from '../services/websocket';
import { TwinSnapshot } from '../types/twin';

const mockSimSnapshot: TwinSnapshot = {
  type: 'snapshot',
  timestamp: '2026-10-15T15:00:00Z',
  source: 'SIMULATION',
  deviceId: 'demo-twin-01',
  architecture: 'A2_EDGE',
  networkCondition: 'B1',
  brokerConnected: true,
  deviceOnline: true,
  telemetryFresh: true,
  risk: 'NORMAL',
  riskLabel: 'Umbrales provisionales pre-piloto',
  sensors: {
    mq2: { raw: 800, baseline: 800, delta: 0 },
    mq5: { raw: 900, baseline: 900, delta: 0 },
  },
  actuation: {
    logicalMitigation: false,
    physicalMitigation: null,
  },
  network: {
    latencyTargetMs: null,
    jitterTargetMs: null,
    lossTargetPct: null,
    isDemonstrative: false,
    label: null,
  },
  observability: {
    lastTelemetryAgeMs: 0,
    localStateObservable: true,
  },
};

describe('DemoControls', () => {
  it('renders all demo controls in SIMULATION mode and dispatches control messages', () => {
    const mockWs = {
      sendControl: vi.fn(),
    } as unknown as TwinWebSocketClient;

    render(<DemoControls snapshot={mockSimSnapshot} wsClient={mockWs} />);

    // Click ALERT scenario
    const alertBtn = screen.getByRole('button', { name: /ALERTA/i });
    fireEvent.click(alertBtn);
    expect(mockWs.sendControl).toHaveBeenCalledWith('setScenario', 'ALERT');

    // Click B2 network
    const b2Btn = screen.getByRole('button', { name: /B2/i });
    fireEvent.click(b2Btn);
    expect(mockWs.sendControl).toHaveBeenCalledWith('setNetwork', 'B2');

    // Click start demo
    const demoBtn = screen.getByRole('button', { name: /Iniciar Secuencia Demo/i });
    fireEvent.click(demoBtn);
    expect(mockWs.sendControl).toHaveBeenCalledWith('startDemo');
  });

  it('disables synthetic scenario controls in LIVE mode', () => {
    const mockWs = {
      sendControl: vi.fn(),
    } as unknown as TwinWebSocketClient;

    const liveSnap: TwinSnapshot = {
      ...mockSimSnapshot,
      source: 'LIVE',
      deviceId: 'esp32-01',
    };

    render(<DemoControls snapshot={liveSnap} wsClient={mockWs} />);

    expect(screen.getByText(/Controles de simulación deshabilitados en modo LIVE/i)).toBeTruthy();

    const alertBtn = screen.getByRole('button', { name: /ALERTA/i });
    expect(alertBtn.hasAttribute('disabled')).toBe(true);
    fireEvent.click(alertBtn);
    expect(mockWs.sendControl).not.toHaveBeenCalled();
  });
});
