import { Component, ErrorInfo, ReactNode } from 'react';

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

export class SceneErrorBoundary extends Component<Props, State> {
  public state: State = {
    hasError: false,
    error: null,
  };

  public static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('SceneErrorBoundary caught an error:', error, errorInfo);
  }

  public render() {
    if (this.state.hasError) {
      return (
        <div
          style={{
            width: '100%',
            height: '100%',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
            alignItems: 'center',
            backgroundColor: '#0f172a',
            color: '#94a3b8',
            padding: '24px',
            textAlign: 'center',
            border: '1px dashed #334155',
            borderRadius: '8px',
          }}
        >
          <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: '#f87171', marginBottom: '8px' }}>
            VISUALIZACIÓN 3D NO DISPONIBLE
          </div>
          <div style={{ fontSize: '0.85rem', color: '#94a3b8', maxWidth: '420px', lineHeight: 1.5 }}>
            El contexto gráfico WebGL no pudo inicializarse en este entorno o fue interrumpido.
            Los datos de telemetría y control operacional continúan activos en el panel 2D.
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
