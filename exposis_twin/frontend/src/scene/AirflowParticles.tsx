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

export const AirflowParticles: React.FC<AirflowParticlesProps> = ({ origin, target, risk, fanActive }) => {
  const pointsRef = useRef<THREE.Points>(null);
  const count = risk === 'ALERT' ? 120 : risk === 'WARNING' ? 60 : 0;

  const positions = useMemo(() => {
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      pos[i * 3] = origin[0] + (Math.random() - 0.5) * 0.6;
      pos[i * 3 + 1] = origin[1] + Math.random() * 0.4;
      pos[i * 3 + 2] = origin[2] + (Math.random() - 0.5) * 0.6;
    }
    return pos;
  }, [count, origin]);

  useFrame((_, delta) => {
    if (!pointsRef.current || count === 0) return;
    const posAttr = pointsRef.current.geometry.attributes.position as THREE.BufferAttribute;
    const array = posAttr.array as Float32Array;

    const speed = fanActive ? 2.5 : 0.8;

    for (let i = 0; i < count; i++) {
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

  if (count === 0) return null;

  const color = risk === 'ALERT' ? '#f87171' : '#fbbf24';

  return (
    <points ref={pointsRef}>
      <bufferGeometry key={count}>
        <bufferAttribute
          attach="attributes-position"
          count={count}
          array={positions}
          itemSize={3}
        />
      </bufferGeometry>
      <pointsMaterial
        size={0.075}
        color={color}
        transparent
        opacity={0.75}
        depthWrite={false}
      />
    </points>
  );
};
