import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { SystemStatus } from './SystemStatus';
import { SensorCard } from './SensorCard';
import { ArchitectureFlow } from './ArchitectureFlow';
import { NetworkStatus } from './NetworkStatus';
import { LiveDataOverlay } from './LiveDataOverlay';
import { TwinSnapshot } from '../types/twin';

const mockSimulationSnapshot: TwinSnapshot = {
  type: 'snapshot',
  timestamp: '2026-10-15T15:00:00Z',
  source: 'SIMULATION',
  deviceId: 'demo-twin-01',
  architecture: 'A2_EDGE',
  networkCondition: 'B2',
  brokerConnected: true,
  deviceOnline: true,
  telemetryFresh: true,
  risk: 'WARNING',
  riskLabel: 'Umbrales provisionales pre-piloto',
  sensors: {
    mq2: { raw: 1020, baseline: 800, delta: 220 },
    mq5: { raw: 1080, baseline: 900, delta: 180 },
  },
  actuation: {
    logicalMitigation: false,
    physicalMitigation: null,
  },
  network: {
    latencyTargetMs: 200,
    jitterTargetMs: 50,
    lossTargetPct: 10,
    isDemonstrative: true,
    label: 'PARÁMETROS DEMOSTRATIVOS',
  },
  observability: {
    lastTelemetryAgeMs: 0,
    localStateObservable: true,
  },
};

describe('SystemStatus & Badges', () => {
  it('renders SIMULATION badge correctly and shows provisional thresholds label', () => {
    render(<SystemStatus snapshot={mockSimulationSnapshot} wsConnected={true} />);
    expect(screen.getByText(/MODO DEMOSTRACIÓN — DATOS SINTÉTICOS/i)).toBeTruthy();
    expect(screen.getByText(/Umbrales provisionales pre-piloto/i)).toBeTruthy();
    expect(screen.queryByText(/LIVE — ESP32-01/i)).toBeNull();
  });

  it('renders LIVE badge when source is LIVE', () => {
    const liveSnap: TwinSnapshot = {
      ...mockSimulationSnapshot,
      source: 'LIVE',
      deviceId: 'esp32-01',
    };
    render(<SystemStatus snapshot={liveSnap} wsConnected={true} />);
    expect(screen.getByText(/LIVE — ESP32-01/i)).toBeTruthy();
    expect(screen.queryByText(/MODO DEMOSTRACIÓN — DATOS SINTÉTICOS/i)).toBeNull();
  });
});

describe('Scientific Honesty & Absence of Forbidden Claims', () => {
  it('renders physical mitigation strictly as N/D and contains no forbidden units', () => {
    const { container } = render(<SystemStatus snapshot={mockSimulationSnapshot} wsConnected={true} />);
    expect(screen.getByText(/N\/D/i)).toBeTruthy();

    const textContent = container.textContent || '';
    expect(textContent).not.toMatch(/\bppm\b/i);
    expect(textContent).not.toMatch(/%LEL/i);
    expect(textContent).not.toMatch(/100\s*%\s*seguro/i);
    expect(textContent).not.toMatch(/probabilidad de explosión/i);
  });
});

describe('SensorCard', () => {
  it('displays raw ADC, baseline, and delta without converting to ppm', () => {
    const { container } = render(
      <SensorCard
        sensorKey="mq2"
        title="Sensor MQ-2 (GLP / Humo)"
        reading={mockSimulationSnapshot.sensors.mq2}
        risk="WARNING"
      />
    );
    expect(screen.getByText(/1020/)).toBeTruthy();
    expect(screen.getByText(/800/)).toBeTruthy();
    expect(screen.getByText(/\+220/)).toBeTruthy();

    const text = container.textContent || '';
    expect(text).not.toMatch(/ppm/i);
    expect(text).not.toMatch(/%LEL/i);
  });
});

describe('NetworkStatus', () => {
  it('renders demonstrative parameters warning in B2 condition', () => {
    render(<NetworkStatus snapshot={mockSimulationSnapshot} />);
    expect(screen.getByText(/PARÁMETROS DEMOSTRATIVOS/i)).toBeTruthy();
    expect(screen.getByText(/200\s*ms/i)).toBeTruthy();
    expect(screen.getByText(/10\s*%/i)).toBeTruthy();
  });
});

describe('ArchitectureFlow', () => {
  it('renders A2 Edge autonomous pipeline with continuity message under B3 outage', () => {
    render(<ArchitectureFlow architecture="A2_EDGE" networkCondition="B3" logicalMitigation={true} />);
    expect(screen.getByText(/A2 — Edge Autónomo/i)).toBeTruthy();
    expect(screen.getByText(/CONTINUIDAD AUTÓNOMA LOCAL/i)).toBeTruthy();
  });

  it('renders A1 Centralized pipeline with broken route warning under B3 outage', () => {
    render(<ArchitectureFlow architecture="A1_CENTRALIZED" networkCondition="B3" logicalMitigation={false} />);
    expect(screen.getByText(/A1 — Centralizado/i)).toBeTruthy();
    expect(screen.getByText(/RUTA CENTRALIZADA INTERRUMPIDA/i)).toBeTruthy();
  });
});

describe('LiveDataOverlay', () => {
  it('shows stale overlay when telemetry is stale in LIVE mode', () => {
    const staleLiveSnap: TwinSnapshot = {
      ...mockSimulationSnapshot,
      source: 'LIVE',
      deviceId: 'esp32-01',
      telemetryFresh: false,
      observability: {
        lastTelemetryAgeMs: 6500,
        localStateObservable: false,
      },
    };
    render(<LiveDataOverlay snapshot={staleLiveSnap} wsConnected={true} />);
    expect(screen.getByText(/OBSERVABILIDAD LOCAL PERDIDA/i)).toBeTruthy();
  });
});
