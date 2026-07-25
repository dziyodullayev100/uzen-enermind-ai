// EnerMind AI (UzEn) - Real-Time Telemetry WebSocket Client Service
// Handles auto-reconnect, keepalive pings, and event listener subscriptions

const getWsUrl = () => {
  if (import.meta.env.VITE_WS_URL) {
    return import.meta.env.VITE_WS_URL;
  }
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const host = window.location.hostname || 'localhost';
  return `${protocol}//${host}:8000/ws/telemetry`;
};

class TelemetryWebSocket {
  constructor() {
    this.socket = null;
    this.listeners = new Set();
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
    this.reconnectDelayMs = 3000;
    this.pingInterval = null;
    this.isExplicitlyClosed = false;
  }

  connect() {
    if (this.socket && (this.socket.readyState === WebSocket.OPEN || this.socket.readyState === WebSocket.CONNECTING)) {
      return;
    }

    this.isExplicitlyClosed = false;
    const wsUrl = getWsUrl();

    try {
      this.socket = new WebSocket(wsUrl);

      this.socket.onopen = () => {
        console.log('[WebSocket] Connected to Telemetry Stream:', wsUrl);
        this.reconnectAttempts = 0;
        this.startKeepAlive();
      };

      this.socket.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          this.notifyListeners(data);
        } catch (err) {
          console.warn('[WebSocket] Received non-JSON payload:', event.data);
        }
      };

      this.socket.onerror = (err) => {
        console.warn('[WebSocket] Connection error:', err);
      };

      this.socket.onclose = () => {
        this.stopKeepAlive();
        console.log('[WebSocket] Connection closed.');
        if (!this.isExplicitlyClosed) {
          this.scheduleReconnect();
        }
      };
    } catch (err) {
      console.warn('[WebSocket] Connection attempt failed:', err);
      this.scheduleReconnect();
    }
  }

  scheduleReconnect() {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      console.warn(`[WebSocket] Max reconnect attempts (${this.maxReconnectAttempts}) reached. Stopping reconnects.`);
      return;
    }

    this.reconnectAttempts += 1;
    const delay = this.reconnectDelayMs * Math.min(this.reconnectAttempts, 3);
    console.log(`[WebSocket] Reconnecting in ${delay}ms (Attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts})...`);
    setTimeout(() => {
      if (!this.isExplicitlyClosed) {
        this.connect();
      }
    }, delay);
  }

  startKeepAlive() {
    this.stopKeepAlive();
    this.pingInterval = setInterval(() => {
      if (this.socket && this.socket.readyState === WebSocket.OPEN) {
        this.socket.send(JSON.stringify({ action: 'PING' }));
      }
    }, 15000);
  }

  stopKeepAlive() {
    if (this.pingInterval) {
      clearInterval(this.pingInterval);
      this.pingInterval = null;
    }
  }

  addListener(callback) {
    if (typeof callback === 'function') {
      this.listeners.add(callback);
    }
    return () => this.removeListener(callback);
  }

  removeListener(callback) {
    this.listeners.delete(callback);
  }

  notifyListeners(data) {
    this.listeners.forEach((listener) => {
      try {
        listener(data);
      } catch (err) {
        console.error('[WebSocket] Error in listener callback:', err);
      }
    });
  }

  disconnect() {
    this.isExplicitlyClosed = true;
    this.stopKeepAlive();
    if (this.socket) {
      this.socket.close();
      this.socket = null;
    }
  }
}

export const telemetryWS = new TelemetryWebSocket();
