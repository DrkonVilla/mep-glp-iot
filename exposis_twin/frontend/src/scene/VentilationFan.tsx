import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { Html } from '@react-three/drei';
import * as THREE from 'three';

interface VentilationFanProps {
  position: [number, number, number];
  isActive: boolean;
}

export const VentilationFan: React.FC<VentilationFanProps> = ({ position, isActive }) => {
  const bladesRef = useRef<THREE.Group>(null);

  useFrame((_, delta) => {
    if (bladesRef.current && isActive) {
      bladesRef.current.rotation.z += delta * 12.0; // Rotate blades quickly when active
    }
  });

  return (
    <group position={position}>
      {/* Outer Duct / Cylindrical Hood */}
      <mesh rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.55, 0.55, 0.35, 24, 1, true]} />
        <meshStandardMaterial color="#475569" metalness={0.7} roughness={0.3} side={THREE.DoubleSide} />
      </mesh>

      {/* Center Motor Hub */}
      <mesh position={[0, 0, 0]} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.15, 0.15, 0.2, 16]} />
        <meshStandardMaterial color="#1e293b" metalness={0.8} roughness={0.4} />
      </mesh>

      {/* Rotating Fan Blades */}
      <group ref={bladesRef}>
        {[0, 1, 2, 3].map((idx) => (
          <mesh key={idx} rotation={[0, 0, (idx * Math.PI) / 2]}>
            <boxGeometry args={[0.1, 0.45, 0.02]} />
            <meshStandardMaterial color="#94a3b8" metalness={0.8} roughness={0.2} />
          </mesh>
        ))}
      </group>

      {/* Status Label */}
      <Html position={[0, 0.65, 0]} center distanceFactor={10} zIndexRange={[100, 0]}>
        <div
          style={{
            backgroundColor: isActive ? 'rgba(59, 130, 246, 0.9)' : 'rgba(30, 41, 59, 0.85)',
            color: '#f8fafc',
            padding: '3px 8px',
            borderRadius: '4px',
            fontSize: '11px',
            fontWeight: 'bold',
            whiteSpace: 'nowrap',
            border: isActive ? '1px solid #3b82f6' : '1px solid #475569',
            boxShadow: isActive ? '0 0 8px rgba(59, 130, 246, 0.5)' : 'none',
            pointerEvents: 'none',
          }}
        >
          Ventilación: {isActive ? 'ACTIVADA (Mitigación Lógica)' : 'DETENIDA'}
        </div>
      </Html>
    </group>
  );
};
