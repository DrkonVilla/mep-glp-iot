import { create } from 'zustand';
import { CameraPreset, TwinSnapshot } from '../types/twin';

interface TwinStoreState {
  snapshot: TwinSnapshot | null;
  wsConnected: boolean;
  cameraPreset: CameraPreset;
  applySnapshot: (snapshot: TwinSnapshot) => void;
  setWsConnected: (connected: boolean) => void;
  setCameraPreset: (preset: CameraPreset) => void;
  resetDemoUi: () => void;
}

export const useTwinStore = create<TwinStoreState>((set) => ({
  snapshot: null,
  wsConnected: false,
  cameraPreset: 'GENERAL',

  applySnapshot: (snapshot: TwinSnapshot) => {
    // Preserve strict invariant: physicalMitigation must remain null
    const safeSnapshot: TwinSnapshot = {
      ...snapshot,
      actuation: {
        ...snapshot.actuation,
        physicalMitigation: null,
      },
    };
    set({ snapshot: safeSnapshot });
  },

  setWsConnected: (wsConnected: boolean) => set({ wsConnected }),

  setCameraPreset: (cameraPreset: CameraPreset) => set({ cameraPreset }),

  resetDemoUi: () => set({
    snapshot: null,
    wsConnected: false,
    cameraPreset: 'GENERAL',
  }),
}));
