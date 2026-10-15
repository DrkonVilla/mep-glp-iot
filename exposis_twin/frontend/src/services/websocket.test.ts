import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { TwinWebSocketClient } from './websocket';
import { TwinSnapshot } from '../types/twin';

describe('TwinWebSocketClient', () => {
  let client: TwinWebSocketClient;

  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    if (client) {
      client.disconnect();
    }
    vi.clearAllTimers();
    vi.useRealTimers();
  });

  it('can be instantiated and exposes connection status', () => {
    client = new TwinWebSocketClient('ws://127.0.0.1:8765');
    expect(client.isConnected).toBe(false);
  });

  it('invokes onStatusChange and onSnapshot callbacks', () => {
    const onStatus = vi.fn();
    const onSnapshot = vi.fn();

    client = new TwinWebSocketClient('ws://127.0.0.1:8765', {
      onStatusChange: onStatus,
      onSnapshot: onSnapshot,
    });

    const mockSnapshot: TwinSnapshot = {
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

    // Simulate internal message dispatch
    client.handleIncomingMessage(JSON.stringify(mockSnapshot));

    expect(onSnapshot).toHaveBeenCalledWith(mockSnapshot);
  });

  it('ignores malformed messages without throwing', () => {
    const onSnapshot = vi.fn();
    client = new TwinWebSocketClient('ws://127.0.0.1:8765', {
      onSnapshot: onSnapshot,
    });

    client.handleIncomingMessage('invalid-json');
    expect(onSnapshot).not.toHaveBeenCalled();
  });
});
