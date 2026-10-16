import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { Html } from '@react-three/drei';
import * as THREE from 'three';
import { RiskLevel } from '../types/twin';

interface SensorNodeProps {
  position: [number, number, number];
  risk: RiskLevel;
  logicalMitigation: boolean;
}

export const SensorNode: React.FC<SensorNodeProps> = ({ position, risk }) => {
  const ledRef = useRef<THREE.Mesh>(null);

  useFrame(({ clock }) => {
    if (!ledRef.current) return;
    const material = ledRef.current.material as THREE.MeshStandardMaterial;
    if (!material || Array.isArray(material) || typeof material.emissiveIntensity === 'undefined') return;
    const t = clock.getElapsedTime();

    if (risk === 'ALERT') {
      // Fast flashing red
      material.emissiveIntensity = Math.sin(t * 10) > 0 ? 2.5 : 0.3;
    } else if (risk === 'WARNING') {
      // Gentle pulsing amber
      material.emissiveIntensity = 0.8 + 0.6 * Math.sin(t * 3);
    } else {
      // Solid steady green
      material.emissiveIntensity = 0.9;
    }
  });

  const ledColor = risk === 'ALERT' ? '#ef4444' : risk === 'WARNING' ? '#f59e0b' : '#10b981';

  return (
    <group position={position}>
      {/* Node Enclosure / Industrial Case */}
      <mesh castShadow receiveShadow>
        <boxGeometry args={[0.5, 0.4, 0.2]} />
        <meshStandardMaterial color="#1e293b" roughness={0.3} metalness={0.7} />
      </mesh>

      {/* Sensor Metal Mesh Head 1 (MQ-2) */}
      <mesh position={[-0.14, 0.22, 0]}>
        <cylinderGeometry args={[0.07, 0.07, 0.1, 16]} />
        <meshStandardMaterial color="#cbd5e1" metalness={0.9} roughness={0.2} />
      </mesh>

      {/* Sensor Metal Mesh Head 2 (MQ-5) */}
      <mesh position={[0.14, 0.22, 0]}>
        <cylinderGeometry args={[0.07, 0.07, 0.1, 16]} />
        <meshStandardMaterial color="#cbd5e1" metalness={0.9} roughness={0.2} />
      </mesh>

      {/* Status LED */}
      <mesh ref={ledRef} position={[0, -0.08, 0.11]}>
        <sphereGeometry args={[0.035, 16, 16]} />
        <meshStandardMaterial color={ledColor} emissive={ledColor} emissiveIntensity={1.0} />
      </mesh>

      {/* Floating Node Info Label */}
      <Html position={[0, 0.45, 0]} center distanceFactor={10} pointerEvents="none" zIndexRange={[100, 0]}>
        <div
          style={{
            backgroundColor: 'rgba(15, 23, 42, 0.9)',
            color: '#f8fafc',
            padding: '3px 8px',
            borderRadius: '4px',
            fontSize: '11px',
            fontWeight: 'bold',
            whiteSpace: 'nowrap',
            border: `1px solid ${ledColor}`,
            boxShadow: `0 0 8px ${ledColor}40`,
            pointerEvents: 'none',
          }}
        >
          Nodo Sensor GLP (MQ-2 / MQ-5)
        </div>
      </Html>
    </group>
  );
};
