import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import { RiskLevel } from '../types/twin';

export interface RiskVisualProperties {
  color: string;
  showZone: boolean;
  opacity: number;
  pulseSpeed: number;
}

export function getRiskVisualProperties(risk: RiskLevel): RiskVisualProperties {
  switch (risk) {
    case 'ALERT':
      return {
        color: '#ef4444',
        showZone: true,
        opacity: 0.22,
        pulseSpeed: 4.0,
      };
    case 'WARNING':
      return {
        color: '#f59e0b',
        showZone: true,
        opacity: 0.14,
        pulseSpeed: 2.0,
      };
    case 'NORMAL':
    default:
      return {
        color: '#10b981',
        showZone: false,
        opacity: 0.0,
        pulseSpeed: 0.0,
      };
  }
}

interface RiskZoneProps {
  position: [number, number, number];
  risk: RiskLevel;
}

export const RiskZone: React.FC<RiskZoneProps> = ({ position, risk }) => {
  const meshRef = useRef<THREE.Mesh>(null);
  const visualProps = getRiskVisualProperties(risk);

  useFrame(({ clock }) => {
    if (!meshRef.current || !visualProps.showZone) return;
    const t = clock.getElapsedTime();
    const scale = 1.0 + 0.06 * Math.sin(t * visualProps.pulseSpeed);
    meshRef.current.scale.set(scale, scale, scale);
  });

  if (!visualProps.showZone) {
    return null;
  }

  return (
    <group position={position}>
      {/* Translucent Gas Risk Envelope (Illustrative / Non-CFD) */}
      <mesh ref={meshRef} position={[0, 0.6, 0]}>
        <sphereGeometry args={[1.35, 32, 32]} />
        <meshStandardMaterial
          color={visualProps.color}
          transparent
          opacity={visualProps.opacity}
          roughness={0.25}
          metalness={0.1}
          depthWrite={false}
          side={THREE.DoubleSide}
        />
      </mesh>
    </group>
  );
};
