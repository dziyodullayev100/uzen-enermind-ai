"""
backend/tests/test_websocket.py — Automated Pytest Suite for FastAPI WebSockets
================================================================================
Tests:
  1. Connection handshake to /ws/telemetry -> Expects CONNECTED welcome payload
  2. Ping / Pong message exchange -> Expects PONG response
  3. Real-time push broadcast upon device toggle (PATCH /api/devices/{id})
"""
import json
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.security import create_access_token, get_password_hash
from app.models.user import User
from app.models.building import Building
from app.models.device import Device
from app.db.session import SessionLocal

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "ws_test@uzen.uz").first()
        if not user:
            user = User(
                email="ws_test@uzen.uz",
                hashed_password=get_password_hash("Password123!"),
                full_name="WebSocket Test User",
                role="admin"
            )
            db.add(user)
            db.commit()
            db.refresh(user)

        building = db.query(Building).filter(Building.owner_id == user.id).first()
        if not building:
            building = Building(name="WS Test Building", address="Test St 1", owner_id=user.id)
            db.add(building)
            db.commit()
            db.refresh(building)

        device = db.query(Device).filter(Device.name == "WS Test Device").first()
        if not device:
            device = Device(
                name="WS Test Device",
                category="HVAC",
                building_id=building.id,
                power_rating_kw=10.0,
                is_active=True
            )
            db.add(device)
            db.commit()
            db.refresh(device)

        yield user.id, device.id
    finally:
        db.close()


class TestWebSocketBackend:
    """Pytest suite for WebSocket endpoint and broadcast manager"""

    def test_websocket_connect_welcome_payload(self):
        with client.websocket_connect("/ws/telemetry") as websocket:
            data = websocket.receive_json()
            assert data["event_type"] == "CONNECTED"
            assert "message" in data
            assert "active_clients" in data
            assert data["active_clients"] >= 1

    def test_websocket_ping_pong(self):
        with client.websocket_connect("/ws/telemetry") as websocket:
            _ = websocket.receive_json()  # Consume CONNECTED welcome
            websocket.send_json({"action": "PING"})
            pong = websocket.receive_json()
            assert pong["event_type"] == "PONG"
            assert "timestamp" in pong

    def test_device_toggle_broadcasts_websocket_event(self, setup_db):
        user_id, device_id = setup_db
        token = create_access_token(subject=user_id)
        headers = {"Authorization": f"Bearer {token}"}

        with client.websocket_connect("/ws/telemetry") as websocket:
            welcome = websocket.receive_json()
            assert welcome["event_type"] == "CONNECTED"

            # Execute PATCH /api/devices/{device_id} to toggle state
            patch_resp = client.patch(
                f"/api/devices/{device_id}",
                json={"is_active": False},
                headers=headers
            )
            assert patch_resp.status_code == 200

            # Expect broadcast event received over WebSocket
            event = websocket.receive_json()
            assert event["event_type"] == "DEVICE_STATE_CHANGED"
            assert event["device_id"] == device_id
            assert event["is_active"] is False
            assert event["name"] == "WS Test Device"
            assert "timestamp" in event
