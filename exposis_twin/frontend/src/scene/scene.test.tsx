import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { SceneErrorBoundary } from './SceneErrorBoundary';
import { getCameraPresetConfig, CAMERA_PRESETS } from './RestaurantScene';
import { getRiskVisualProperties } from './RiskZone';

describe('SceneErrorBoundary', () => {
  it('renders fallback banner when a child component throws an error', () => {
    const ProblematicComponent = () => {
      throw new Error('WebGL Context Lost Simulated');
    };

    render(
      <SceneErrorBoundary>
        <ProblematicComponent />
      </SceneErrorBoundary>
    );

    expect(screen.getByText(/VISUALIZACIÓN 3D NO DISPONIBLE/i)).toBeTruthy();
  });
});

describe('Camera Presets', () => {
  it('supports exactly GENERAL, COCINAS, and SENSOR presets with distinct positions', () => {
    expect(CAMERA_PRESETS).toContain('GENERAL');
    expect(CAMERA_PRESETS).toContain('COCINAS');
    expect(CAMERA_PRESETS).toContain('SENSOR');

    const generalCfg = getCameraPresetConfig('GENERAL');
    const cocinasCfg = getCameraPresetConfig('COCINAS');
    const sensorCfg = getCameraPresetConfig('SENSOR');

    expect(generalCfg.position).not.toEqual(cocinasCfg.position);
    expect(cocinasCfg.position).not.toEqual(sensorCfg.position);
  });
});

describe('Risk Visual Properties', () => {
  it('maps NORMAL to green without pulsing zone', () => {
    const props = getRiskVisualProperties('NORMAL');
    expect(props.color).toBe('#10b981');
    expect(props.showZone).toBe(false);
  });

  it('maps WARNING to amber with translucent zone', () => {
    const props = getRiskVisualProperties('WARNING');
    expect(props.color).toBe('#f59e0b');
    expect(props.showZone).toBe(true);
  });

  it('maps ALERT to red with active alert zone', () => {
    const props = getRiskVisualProperties('ALERT');
    expect(props.color).toBe('#ef4444');
    expect(props.showZone).toBe(true);
  });
});
