import { ControlMessage, TwinSnapshot } from '../types/twin';

export interface TwinWebSocketClientOptions {
  onSnapshot?: (snapshot: TwinSnapshot) => void;
  onStatusChange?: (connected: boolean) => void;
  onError?: (err: unknown) => void;
  reconnectIntervalMs?: number;
}

export class TwinWebSocketClient {
  private url: string;
  private options: TwinWebSocketClientOptions;
  private ws: WebSocket | null = null;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private shouldReconnect: boolean = true;
  public isConnected: boolean = false;

  constructor(url: string = 'ws://127.0.0.1:8765', options: TwinWebSocketClientOptions = {}) {
    this.url = url;
    this.options = options;
  }

  public connect(): void {
    if (typeof window === 'undefined' || typeof WebSocket === 'undefined') {
      return;
    }
    if (this.ws && (this.ws.readyState === WebSocket.CONNECTING || this.ws.readyState === WebSocket.OPEN)) {
      return;
    }

    this.shouldReconnect = true;
    try {
      this.ws = new WebSocket(this.url);

      this.ws.onopen = () => {
        this.isConnected = true;
        this.options.onStatusChange?.(true);
      };

      this.ws.onclose = () => {
        this.isConnected = false;
        this.options.onStatusChange?.(false);
        this.ws = null;
        if (this.shouldReconnect) {
          this.scheduleReconnect();
        }
      };

      this.ws.onerror = (event) => {
        this.options.onError?.(event);
      };

      this.ws.onmessage = (event) => {
        if (typeof event.data === 'string') {
          this.handleIncomingMessage(event.data);
        }
      };
    } catch (err) {
      this.options.onError?.(err);
      this.scheduleReconnect();
    }
  }

  public disconnect(): void {
    this.shouldReconnect = false;
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    this.isConnected = false;
    this.options.onStatusChange?.(false);
  }

  public sendControl(action: ControlMessage['action'], value?: string): void {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      console.warn('Cannot send control message: WebSocket is not open');
      return;
    }
    const message: ControlMessage = {
      type: 'control',
      action,
      value,
    };
    this.ws.send(JSON.stringify(message));
  }

  public handleIncomingMessage(rawText: string): void {
    try {
      const data = JSON.parse(rawText);
      if (data && data.type === 'snapshot') {
        this.options.onSnapshot?.(data as TwinSnapshot);
      }
    } catch {
      // Safely ignore malformed packets without crashing client
    }
  }

  private scheduleReconnect(): void {
    if (this.reconnectTimer || !this.shouldReconnect) {
      return;
    }
    const delay = this.options.reconnectIntervalMs || 2000;
    this.reconnectTimer = setTimeout(() => {
      this.reconnectTimer = null;
      this.connect();
    }, delay);
  }
}
