"""
backend/app/api/websocket.py — Real-Time Telemetry WebSocket Handler & Connection Manager
==========================================================================================
Provides native FastAPI WebSocket stream at /ws/telemetry.
Broadcasts real-time load, solar, device toggles, and periodic 5s telemetry heartbeats.
"""
import asyncio
import json
from datetime import datetime, timezone
from typing import List, Dict, Any
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(tags=["WebSockets"])

class ConnectionManager:
    """Manages active WebSocket connections & broadcasts JSON events"""
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        # Send initial welcome payload
        welcome_payload = {
            "event_type": "CONNECTED",
            "message": "Connected to EnerMind AI Real-Time Telemetry Stream",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "active_clients": len(self.active_connections)
        }
        await websocket.send_text(json.dumps(welcome_payload))

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: Dict[str, Any]):
        """Broadcasts JSON payload to all active WebSocket clients"""
        if not self.active_connections:
            return

        payload_str = json.dumps(message)
        disconnected_clients = []

        for connection in self.active_connections:
            try:
                await connection.send_text(payload_str)
            except Exception:
                disconnected_clients.append(connection)

        for conn in disconnected_clients:
            self.disconnect(conn)

    def broadcast_sync(self, message: Dict[str, Any]):
        """Helper to broadcast from synchronous route handlers"""
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.broadcast(message))
        except RuntimeError:
            asyncio.run(self.broadcast(message))


manager = ConnectionManager()


@router.websocket("/ws/telemetry")
async def websocket_telemetry_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint: /ws/telemetry
    Receives incoming pings & streams real-time device load updates.
    """
    await manager.connect(websocket)
    try:
        while True:
            # Wait for client messages or keepalive pings
            data = await websocket.receive_text()
            try:
                parsed = json.loads(data)
                if parsed.get("action") == "PING":
                    pong_resp = {
                        "event_type": "PONG",
                        "timestamp": datetime.now(timezone.utc).isoformat()
                    }
                    await websocket.send_text(json.dumps(pong_resp))
            except Exception:
                pass
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)
