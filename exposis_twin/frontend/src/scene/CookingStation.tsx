import React from 'react';
import { Html } from '@react-three/drei';

interface CookingStationProps {
  id: number;
  label: string;
  position: [number, number, number];
  isEventSource?: boolean;
}

export const CookingStation: React.FC<CookingStationProps> = ({ id: _id, label, position, isEventSource = false }) => {
  return (
    <group position={position}>
      {/* Counter Base */}
      <mesh position={[0, 0.45, 0]} castShadow receiveShadow>
        <boxGeometry args={[1.6, 0.9, 1.2]} />
        <meshStandardMaterial color="#475569" roughness={0.35} metalness={0.5} />
      </mesh>

      {/* Stainless Steel Cooktop Surface */}
      <mesh position={[0, 0.92, 0]} receiveShadow>
        <boxGeometry args={[1.7, 0.04, 1.3]} />
        <meshStandardMaterial color="#cbd5e1" roughness={0.15} metalness={0.85} />
      </mesh>

      {/* Dual Burners */}
      <mesh position={[-0.45, 0.95, 0]}>
        <cylinderGeometry args={[0.22, 0.22, 0.03, 16]} />
        <meshStandardMaterial color="#1e293b" roughness={0.8} />
      </mesh>
      <mesh position={[0.45, 0.95, 0]}>
        <cylinderGeometry args={[0.22, 0.22, 0.03, 16]} />
        <meshStandardMaterial color="#1e293b" roughness={0.8} />
      </mesh>

      {/* Burner Flame Rings (visual indicator if event source) */}
      {isEventSource && (
        <mesh position={[0, 0.96, 0]}>
          <ringGeometry args={[0.08, 0.18, 16]} />
          <meshBasicMaterial color="#38bdf8" transparent opacity={0.6} />
        </mesh>
      )}

      {/* 3D Floating Station Label */}
      <Html position={[0, 1.3, 0]} center distanceFactor={10} pointerEvents="none" zIndexRange={[100, 0]}>
        <div
          style={{
            backgroundColor: isEventSource ? 'rgba(239, 68, 68, 0.85)' : 'rgba(30, 41, 59, 0.85)',
            color: '#f8fafc',
            padding: '3px 8px',
            borderRadius: '4px',
            fontSize: '11px',
            fontWeight: 'bold',
            whiteSpace: 'nowrap',
            border: isEventSource ? '1px solid #ef4444' : '1px solid #475569',
            boxShadow: '0 2px 4px rgba(0,0,0,0.4)',
            pointerEvents: 'none',
          }}
        >
          {label} {isEventSource ? '⚠️ (Fuga Simulada)' : ''}
        </div>
      </Html>
    </group>
  );
};
