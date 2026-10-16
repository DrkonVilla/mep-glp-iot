import React, { useRef, useEffect } from 'react';
import { Canvas, useThree, useFrame } from '@react-three/fiber';
import { OrbitControls } from '@react-three/drei';
import * as THREE from 'three';
import { CameraPreset, TwinSnapshot } from '../types/twin';
import { CookingStation } from './CookingStation';
import { SensorNode } from './SensorNode';
import { VentilationFan } from './VentilationFan';
import { RiskZone } from './RiskZone';
import { AirflowParticles } from './AirflowParticles';
import { SceneErrorBoundary } from './SceneErrorBoundary';

export const CAMERA_PRESETS: CameraPreset[] = ['GENERAL', 'COCINAS', 'SENSOR'];

export interface CameraConfig {
  position: [number, number, number];
  target: [number, number, number];
  fov: number;
}

export function getCameraPresetConfig(preset: CameraPreset): CameraConfig {
  switch (preset) {
    case 'COCINAS':
      return {
        position: [0, 3.2, 4.2],
        target: [0, 0.9, 0],
        fov: 50,
      };
    case 'SENSOR':
      return {
        position: [0, 2.2, -0.6],
        target: [0, 1.8, -1.8],
        fov: 40,
      };
    case 'GENERAL':
    default:
      return {
        position: [6.5, 7.5, 8.5],
        target: [0, 1.0, 0],
        fov: 45,
      };
  }
}

const CameraController: React.FC<{ preset: CameraPreset }> = ({ preset }) => {
  const { camera } = useThree();
  const targetVec = useRef(new THREE.Vector3());
  const destVec = useRef(new THREE.Vector3());
  const isTransitioning = useRef(false);
  const prevPreset = useRef<CameraPreset | null>(null);

  useEffect(() => {
    if (prevPreset.current !== preset) {
      prevPreset.current = preset;
      const config = getCameraPresetConfig(preset);
      targetVec.current.set(...config.target);
      destVec.current.set(...config.position);
      isTransitioning.current = true;
    }
  }, [preset]);

  useFrame((_, delta) => {
    if (!isTransitioning.current) return;
    camera.position.lerp(destVec.current, delta * 3.5);
    camera.lookAt(targetVec.current);

    if (camera.position.distanceTo(destVec.current) < 0.05) {
      camera.position.copy(destVec.current);
      camera.lookAt(targetVec.current);
      isTransitioning.current = false;
    }
  });

  return null;
};

interface RestaurantSceneProps {
  snapshot: TwinSnapshot | null;
  cameraPreset: CameraPreset;
}

export const RestaurantScene: React.FC<RestaurantSceneProps> = ({ snapshot, cameraPreset }) => {
  const risk = snapshot?.risk ?? 'NORMAL';
  const fanActive = snapshot?.actuation.logicalMitigation ?? false;

  return (
    <SceneErrorBoundary>
      <div style={{ width: '100%', height: '100%', position: 'relative' }}>
        <Canvas
          shadows
          camera={{ position: [6.5, 7.5, 8.5], fov: 45 }}
          style={{ width: '100%', height: '100%', backgroundColor: '#090d16' }}
        >
          <CameraController preset={cameraPreset} />
          <OrbitControls
            makeDefault
            enablePan={true}
            enableZoom={true}
            enableRotate={true}
            maxPolarAngle={Math.PI / 2 - 0.05} // Do not dip below floor
            minDistance={2}
            maxDistance={20}
          />

          {/* Lighting: Enhanced brightness and contrast for fair exhibition */}
          <ambientLight intensity={0.85} />
          <directionalLight
            position={[6, 12, 6]}
            intensity={1.5}
            castShadow
            shadow-mapSize-width={1024}
            shadow-mapSize-height={1024}
          />
          <directionalLight position={[-6, 7, 4]} intensity={0.7} color="#93c5fd" />
          <pointLight position={[0, 4.5, 0]} intensity={0.6} />

          {/* Floor Grid & Floor Surface */}
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]} receiveShadow>
            <planeGeometry args={[16, 14]} />
            <meshStandardMaterial color="#0f172a" roughness={0.7} />
          </mesh>
          <gridHelper args={[16, 16, '#334155', '#1e293b']} position={[0, 0.005, 0]} />

          {/* Kitchen Back Wall */}
          <mesh position={[0, 2.5, -2.5]} receiveShadow>
            <planeGeometry args={[16, 5]} />
            <meshStandardMaterial color="#1e293b" roughness={0.8} />
          </mesh>

          {/* Cooking Stations: Cocina 1, Cocina 2 (event source), Cocina 3 */}
          <CookingStation id={1} label="Cocina 1" position={[-2.4, 0, 0]} isEventSource={false} />
          <CookingStation id={2} label="Cocina 2" position={[0, 0, 0]} isEventSource={risk !== 'NORMAL'} />
          <CookingStation id={3} label="Cocina 3" position={[2.4, 0, 0]} isEventSource={false} />

          {/* Central GLP Sensor Node mounted on back wall */}
          <SensorNode position={[0, 1.8, -2.35]} risk={risk} logicalMitigation={fanActive} />

          {/* Industrial Extractor / Ventilation Fan */}
          <VentilationFan position={[0, 3.4, -2.2]} isActive={fanActive} />

          {/* Risk Zone (Spherical envelope around station 2) */}
          <RiskZone position={[0, 0.9, 0]} risk={risk} />

          {/* Airflow Particles drifting towards ventilation */}
          <AirflowParticles
            origin={[0, 1.0, 0]}
            target={[0, 3.4, -2.2]}
            risk={risk}
            fanActive={fanActive}
          />
        </Canvas>
      </div>
    </SceneErrorBoundary>
  );
};
