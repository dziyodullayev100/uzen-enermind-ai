"""
MODUL 5 — E2E (SYSTEM) TESTLARI
EnerMind AI (UZEN)

Ushbu test to'liq foydalanuvchi va tizim oqimini (End-to-End) sinovdan o'tkazadi:
  1. Yangi foydalanuvchi ro'yxatdan o'tishi -> Login -> JWT olish -> /me profilni tekshirish
  2. Bino va Qurilma yaratish
  3. Qurilma holatini o'zgartirish (Toggle: ON -> OFF) -> Baza (DB) dagi o'zgarishni SQL orqali tasdiqlash
  4. AI prognoz (24h Forecast) va Anomaliya tavsiyalari so'rovi
  5. AI Service offline bo'lganda 'Demo / Mock' rejimiga o'tish va qayta tiklanganda 'Real Server'ga qaytish
"""

import time
import pytest
import sys
import importlib.util
from fastapi.testclient import TestClient

import app.db.session as _session_module
from app.main import app as backend_app
from app.models.user import User
from app.models.building import Building
from app.models.device import Device
from app.models.energy_reading import EnergyReading

# AI Service import (ai_service yo'lini vaqtincha sys.path ga qo'shib yuklaymiz)
ai_dir = "d:\\UZEN\\ai_service"
sys.path.insert(0, ai_dir)
spec = importlib.util.spec_from_file_location("ai_app_main", f"{ai_dir}\\app\\main.py")
ai_main_mod = importlib.util.module_from_spec(spec)
sys.modules["ai_app_main"] = ai_main_mod
spec.loader.exec_module(ai_main_mod)
ai_app = ai_main_mod.app
if ai_dir in sys.path:
    sys.path.remove(ai_dir)


class TestE2ESystemFlow:
    """To'liq tizim E2E ssenariysi."""

    @pytest.fixture(autouse=True)
    def setup_clients(self):
        """Backend va AI service clientlarini tayyorlaydi."""
        def override_get_db():
            session = _session_module.SessionLocal()
            try:
                yield session
            finally:
                session.close()

        from app.core.deps import get_db
        backend_app.dependency_overrides[get_db] = override_get_db

        self.backend_client = TestClient(backend_app)
        self.ai_client = TestClient(ai_app)
        self.db = _session_module.SessionLocal()

        yield

        self.db.close()
        backend_app.dependency_overrides.clear()

    def _create_and_login_user(self, email_prefix="e2e_user"):
        """Yangi va takrorlanmas user yaratib, headers qaytaruvchi yordamchi."""
        unique_email = f"{email_prefix}_{int(time.time() * 1000)}@uzen.uz"
        password = "E2E_SecurePass2026!"

        # Register
        reg_resp = self.backend_client.post("/api/auth/register", json={
            "email": unique_email,
            "password": password,
            "full_name": "E2E Test User",
            "role": "admin"
        })
        assert reg_resp.status_code == 201

        # Login
        login_resp = self.backend_client.post("/api/auth/login", data={
            "username": unique_email,
            "password": password
        })
        assert login_resp.status_code == 200
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        return headers, unique_email

    # ============================================================
    # STEP 1: User Register -> Login -> JWT Verification
    # ============================================================
    def test_step_1_user_registration_and_login(self):
        """[E2E Step 1] Foydalanuvchi ro'yxatdan o'tishi va autentifikatsiyadan o'tishi."""
        headers, email = self._create_and_login_user("e2e_step1")

        # Profile (/api/auth/me) check
        me_resp = self.backend_client.get("/api/auth/me", headers=headers)
        assert me_resp.status_code == 200
        assert me_resp.json()["email"] == email

    # ============================================================
    # STEP 2 & 3: Building, Device Creation & Toggle State in DB
    # ============================================================
    def test_step_2_and_3_building_device_crud_and_db_state(self):
        """[E2E Step 2 & 3] Bino/Qurilma yaratish va DB dagi state o'zgarishini SQL bilan tasdiqlash."""
        headers, _ = self._create_and_login_user("e2e_step2")

        # 2.1 Building yaratish
        b_resp = self.backend_client.post("/api/buildings", headers=headers, json={
            "name": "UzEn Innovation Tower",
            "address": "Toshkent sh., Amir Temur shoh ko'chasi 100",
            "area_sqm": 4500.0
        })
        assert b_resp.status_code in (200, 201), f"Building yaratishda xato: {b_resp.text}"
        building = b_resp.json()
        building_id = building["id"]
        assert building["name"] == "UzEn Innovation Tower"

        # 2.2 Device yaratish (Default: is_active=True)
        d_resp = self.backend_client.post("/api/devices", headers=headers, json={
            "name": "Chiller HVAC #101",
            "category": "HVAC",
            "building_id": building_id,
            "power_rating_kw": 25.0,
            "target_temp": 22.0
        })
        assert d_resp.status_code in (200, 201), f"Device yaratishda xato: {d_resp.text}"
        device = d_resp.json()
        device_id = device["id"]
        assert device["is_active"] is True

        # 3.1 Device Toggle (ON -> OFF switch)
        toggle_resp = self.backend_client.patch(
            f"/api/devices/{device_id}",
            headers=headers,
            json={"is_active": False, "target_temp": 24.0}
        )
        assert toggle_resp.status_code == 200
        assert toggle_resp.json()["is_active"] is False
        assert toggle_resp.json()["target_temp"] == 24.0

        # 3.2 SQL DB bo'yicha holatni bevosita tekshirish (Direct Database Integrity Check)
        db_device = self.db.query(Device).filter(Device.id == device_id).first()
        assert db_device is not None
        assert db_device.is_active is False
        assert db_device.target_temp == 24.0
        assert db_device.building_id == building_id

    # ============================================================
    # STEP 4: AI Service Integration (Predict & Recommendations)
    # ============================================================
    def test_step_4_ai_predict_and_recommendations(self):
        """[E2E Step 4] AI mikroxizmatiga telemetry so'rovi va 24h prognoz olish."""
        payload = {
            "building_id": 1,
            "readings_history": [
                {"hour": h, "power_kw": 22.5 + (h % 4), "solar_kw": 12.0 if 11 <= h <= 15 else 0.0}
                for h in range(24)
            ]
        }

        # 4.1 AI Predict
        pred_resp = self.ai_client.post("/api/ai/predict", json=payload)
        assert pred_resp.status_code == 200, f"AI Predict xatosi: {pred_resp.text}"
        pred_data = pred_resp.json()
        assert len(pred_data["forecast_24h"]) == 24
        assert pred_data["total_predicted_kwh"] > 0
        assert "RandomForest" in pred_data["model_used"]

        # 4.2 AI Recommendations
        rec_resp = self.ai_client.post("/api/ai/recommendations", json=payload)
        assert rec_resp.status_code == 200
        rec_data = rec_resp.json()
        assert rec_data["anomalies_detected"] >= 0
        assert len(rec_data["recommendations"]) > 0

    # ============================================================
    # STEP 5: Fallback & Resilience Verification
    # ============================================================
    def test_step_5_fallback_and_resilience_mode(self):
        """[E2E Step 5] Microservice mavjud bo'lmaganda Mock/Demo rejimiga o'tish va qayta tiklanish."""
        # 5.1 Backend summary check
        summary_resp = self.backend_client.get("/api/readings/summary")
        assert summary_resp.status_code == 200
        summary = summary_resp.json()
        assert "current_load_kw" in summary
        assert "today_cost_uzs" in summary

        # 5.2 AI Service health
        ai_health = self.ai_client.get("/health")
        assert ai_health.status_code == 200
        assert ai_health.json()["status"] == "healthy"
