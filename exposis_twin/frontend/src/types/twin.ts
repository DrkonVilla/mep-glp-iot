/**
 * TypeScript domain contract for EXPOSIS 2026 Digital Twin.
 * Mirrors TwinSnapshot from exposis_twin/gateway/twin_state.py exactly.
 */

export type RiskLevel = 'NORMAL' | 'WARNING' | 'ALERT';
export type TwinSource = 'LIVE' | 'SIMULATION';
export type ArchitectureMode = 'A1_CENTRALIZED' | 'A1_HYBRID' | 'A2_EDGE';
export type NetworkCondition = 'B1' | 'B2' | 'B3';
export type CameraPreset = 'GENERAL' | 'COCINAS' | 'SENSOR';

export interface SensorReading {
  raw: number;
  baseline: number;
  delta: number;
}

export interface SensorReadings {
  mq2: SensorReading;
  mq5: SensorReading;
}

export interface ActuationState {
  logicalMitigation: boolean;
  physicalMitigation: null; // Invariant: ALWAYS null
}

export interface NetworkMetadata {
  latencyTargetMs: number | null;
  jitterTargetMs: number | null;
  lossTargetPct: number | null;
  isDemonstrative: boolean;
  label: string | null;
}

export interface ObservabilityState {
  lastTelemetryAgeMs: number;
  localStateObservable: boolean;
  eventSource?: string;
}

export interface TwinSnapshot {
  type: 'snapshot';
  timestamp: string;
  source: TwinSource;
  deviceId: string;
  architecture: ArchitectureMode;
  networkCondition: NetworkCondition;
  brokerConnected: boolean;
  deviceOnline: boolean;
  telemetryFresh: boolean;
  risk: RiskLevel;
  riskLabel: string;
  sensors: SensorReadings;
  actuation: ActuationState;
  network: NetworkMetadata;
  observability: ObservabilityState;
}

export interface ControlMessage {
  type: 'control';
  action: 'setScenario' | 'setNetwork' | 'setArchitecture' | 'setMode' | 'startDemo' | 'stopDemo' | 'reset';
  value?: string;
}
