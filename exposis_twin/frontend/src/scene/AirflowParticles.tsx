import React, { useMemo, useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import { RiskLevel } from '../types/twin';

interface AirflowParticlesProps {
  origin: [number, number, number];
  target: [number, number, number];
  risk: RiskLevel;
  fanActive: boolean;
}

const MAX_PARTICLES = 120;
 
export const AirflowParticles: React.FC<AirflowParticlesProps> = ({ origin, target, risk, fanActive }) => {
  const pointsRef = useRef<THREE.Points>(null);

  const positions = useMemo(() => {
    const pos = new Float32Array(MAX_PARTICLES * 3);
    for (let i = 0; i < MAX_PARTICLES; i++) {
      pos[i * 3] = origin[0] + (Math.random() - 0.5) * 0.6;
      pos[i * 3 + 1] = origin[1] + Math.random() * 0.4;
      pos[i * 3 + 2] = origin[2] + (Math.random() - 0.5) * 0.6;
    }
    return pos;
  }, [origin]);

  useFrame((_, delta) => {
    if (!pointsRef.current) return;
    const geom = pointsRef.current.geometry;
    if (!geom || !geom.attributes || !geom.attributes.position) return;
    const posAttr = geom.attributes.position as THREE.BufferAttribute;
    if (!posAttr || !posAttr.array) return;
    const array = posAttr.array as Float32Array;
    if (array.length < MAX_PARTICLES * 3) return;

    const activeCount = risk === 'ALERT' ? 120 : risk === 'WARNING' ? 60 : 0;
    geom.setDrawRange(0, activeCount);

    if (activeCount === 0) return;

    const speed = fanActive ? 2.5 : 0.8;

    for (let i = 0; i < activeCount; i++) {
      const idx = i * 3;
      // Drift upwards towards fan if active, otherwise gently rise
      if (fanActive) {
        array[idx] += (target[0] - array[idx]) * delta * speed;
        array[idx + 1] += (target[1] - array[idx + 1]) * delta * speed;
        array[idx + 2] += (target[2] - array[idx + 2]) * delta * speed;
      } else {
        array[idx + 1] += delta * 0.4;
        array[idx] += Math.sin(array[idx + 1] * 3 + i) * delta * 0.08;
      }

      // Reset when reaching extractor fan duct or exceeding ceiling
      const distToFan = Math.hypot(
        array[idx] - target[0],
        array[idx + 1] - target[1],
        array[idx + 2] - target[2]
      );

      if ((fanActive && distToFan < 0.35) || array[idx + 1] > target[1] + 0.3) {
        array[idx] = origin[0] + (Math.random() - 0.5) * 0.5;
        array[idx + 1] = origin[1] + Math.random() * 0.1;
        array[idx + 2] = origin[2] + (Math.random() - 0.5) * 0.5;
      }
    }
    posAttr.needsUpdate = true;
  });

  const isVisible = risk !== 'NORMAL';
  const color = risk === 'ALERT' ? '#f87171' : '#fbbf24';
  const opacity = risk === 'ALERT' ? 0.8 : 0.55;

  return (
    <points ref={pointsRef} visible={isVisible}>
      <bufferGeometry>
        <bufferAttribute
          attach="attributes-position"
          count={MAX_PARTICLES}
          array={positions}
          itemSize={3}
        />
      </bufferGeometry>
      <pointsMaterial
        size={0.075}
        color={color}
        transparent
        opacity={opacity}
        depthWrite={false}
      />
    </points>
  );
};
