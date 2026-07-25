import { describe, it, expect, vi, beforeEach } from 'vitest';
import { telemetryWS } from '../services/websocket';

describe('Frontend WebSocket Client (telemetryWS)', () => {
  beforeEach(() => {
    telemetryWS.disconnect();
    telemetryWS.listeners.clear();
  });

  it('allows registering and unregistering event listeners', () => {
    const callback = vi.fn();
    const unsubscribe = telemetryWS.addListener(callback);

    expect(telemetryWS.listeners.has(callback)).toBe(true);

    telemetryWS.notifyListeners({ event_type: 'TEST', data: 123 });
    expect(callback).toHaveBeenCalledWith({ event_type: 'TEST', data: 123 });

    unsubscribe();
    expect(telemetryWS.listeners.has(callback)).toBe(false);
  });

  it('notifies multiple listeners on DEVICE_STATE_CHANGED broadcast', () => {
    const listener1 = vi.fn();
    const listener2 = vi.fn();

    telemetryWS.addListener(listener1);
    telemetryWS.addListener(listener2);

    const payload = {
      event_type: 'DEVICE_STATE_CHANGED',
      device_id: 1,
      name: 'HVAC Chiller',
      is_active: false,
      timestamp: '2026-07-25T15:00:00Z'
    };

    telemetryWS.notifyListeners(payload);

    expect(listener1).toHaveBeenCalledWith(payload);
    expect(listener2).toHaveBeenCalledWith(payload);
  });
});
