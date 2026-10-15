import { describe, it, expect, beforeEach } from 'vitest';
import { useTwinStore } from './twinStore';
import { TwinSnapshot } from '../types/twin';

describe('twinStore', () => {
  beforeEach(() => {
    useTwinStore.getState().resetDemoUi();
  });

  it('initializes with default disconnected state and GENERAL camera', () => {
    const state = useTwinStore.getState();
    expect(state.wsConnected).toBe(false);
    expect(state.cameraPreset).toBe('GENERAL');
    expect(state.snapshot).toBeNull();
  });

  it('applies snapshot and strictly preserves physicalMitigation as null', () => {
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
      risk: 'ALERT',
      riskLabel: 'Umbrales provisionales pre-piloto',
      sensors: {
        mq2: { raw: 1250, baseline: 800, delta: 450 },
        mq5: { raw: 1300, baseline: 900, delta: 400 },
      },
      actuation: {
        logicalMitigation: true,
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

    useTwinStore.getState().applySnapshot(mockSnapshot);

    const updated = useTwinStore.getState();
    expect(updated.snapshot).toEqual(mockSnapshot);
    expect(updated.snapshot?.actuation.physicalMitigation).toBeNull();
    expect(updated.snapshot?.risk).toBe('ALERT');
    expect(updated.snapshot?.deviceId).toBe('demo-twin-01');
  });

  it('updates camera preset', () => {
    useTwinStore.getState().setCameraPreset('COCINAS');
    expect(useTwinStore.getState().cameraPreset).toBe('COCINAS');

    useTwinStore.getState().setCameraPreset('SENSOR');
    expect(useTwinStore.getState().cameraPreset).toBe('SENSOR');
  });

  it('updates wsConnected state without mutating existing snapshot', () => {
    const mockSnapshot: TwinSnapshot = {
      type: 'snapshot',
      timestamp: '2026-10-15T15:00:00Z',
      source: 'LIVE',
      deviceId: 'esp32-01',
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

    useTwinStore.getState().applySnapshot(mockSnapshot);
    useTwinStore.getState().setWsConnected(true);
    expect(useTwinStore.getState().wsConnected).toBe(true);

    useTwinStore.getState().setWsConnected(false);
    expect(useTwinStore.getState().wsConnected).toBe(false);
    // Snapshot is preserved for dimmed fallback display!
    expect(useTwinStore.getState().snapshot).toEqual(mockSnapshot);
  });
});
