"""
MODUL 5 — REAL LIVE SYSTEM / E2E TESTLARI
EnerMind AI (UZEN)

Ushbu test `docker compose up --build` orqali ko'tarilgan HAQIQIY Docker konteynerlariga
chinakam tarmoq (real network sockets) orqali HTTP so'rovlar yuboradi:
  - Backend:    http://localhost:8000/api
  - AI Service: http://localhost:8001/api/ai
  - DB:         PostgreSQL Docker (uzen_db)

Eslatma: Konteynerlar offline bo'lsa, test `pytest.skip` bilan o'tkazib yuboriladi,
ishlab turganda esa 100% chinakam E2E oqimini bajaradi.
"""

import time
import pytest
import requests

# Base URL lar
BACKEND_BASE_URL = "http://localhost:8000/api"
AI_SERVICE_BASE_URL = "http://localhost:8001/api/ai"
BACKEND_ROOT_URL = "http://localhost:8000"
AI_SERVICE_HEALTH_URL = "http://localhost:8001/health"


def is_live_cluster_online() -> bool:
    """Konteynerlar port 8000 va 8001 da ochiq ekanini tekshiradi."""
    try:
        r1 = requests.get(BACKEND_ROOT_URL, timeout=1.5)
        r2 = requests.get(AI_SERVICE_HEALTH_URL, timeout=1.5)
        return r1.status_code == 200 and r2.status_code == 200
    except requests.RequestException:
        return False


# Agar Docker konteynerlar yoniq bo'lmasa testlarni skip qiladi
pytestmark = pytest.mark.skipif(
    not is_live_cluster_online(),
    reason="Docker containers (http://localhost:8000 va http://localhost:8001) yoniq emas."
)


class TestE2ELiveCluster:
    """Haqiqiy Docker konteynerlar klasteriga jonli E2E testlar."""

    @pytest.fixture(autouse=True)
    def setup_live_session(self):
        """Har bir test uchun alohida HTTP session."""
        self.session = requests.Session()
        yield
        self.session.close()

    def _create_and_login_live_user(self, email_prefix="live_e2e"):
        """Real backend ga user ro'yxatdan o'tkazib JWT token oladi."""
        unique_email = f"{email_prefix}_{int(time.time() * 1000)}@uzen.uz"
        password = "LiveE2E_SecurePass2026!"

        # 1. Register
        reg_resp = self.session.post(
            f"{BACKEND_BASE_URL}/auth/register",
            json={
                "email": unique_email,
                "password": password,
                "full_name": "Live Docker E2E Tester",
                "role": "admin"
            },
            timeout=5.0
        )
        assert reg_resp.status_code == 201, f"Live Register xatosi: {reg_resp.text}"

        # 2. Login
        login_resp = self.session.post(
            f"{BACKEND_BASE_URL}/auth/login",
            data={
                "username": unique_email,
                "password": password
            },
            timeout=5.0
        )
        assert login_resp.status_code == 200, f"Live Login xatosi: {login_resp.text}"
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        return headers, unique_email

    # ============================================================
    # STEP 1: Real Auth Flow (Register -> Login -> JWT -> /me)
    # ============================================================
    def test_live_step_1_auth_flow(self):
        """[Live E2E Step 1] http://localhost:8000/api/auth real JWT autentifikatsiyasi."""
        headers, email = self._create_and_login_live_user("live_step1")

        me_resp = self.session.get(f"{BACKEND_BASE_URL}/auth/me", headers=headers, timeout=5.0)
        assert me_resp.status_code == 200
        assert me_resp.json()["email"] == email

    # ============================================================
    # STEP 2 & 3: Real Building, Device CRUD & Real DB State Update
    # ============================================================
    def test_live_step_2_and_3_building_device_toggle(self):
        """[Live E2E Step 2 & 3] Real Backend va Postgres serverda Bino/Qurilma yaratish va Toggle."""
        headers, _ = self._create_and_login_live_user("live_step2")

        # 1. Real Building yaratish
        b_resp = self.session.post(
            f"{BACKEND_BASE_URL}/buildings",
            headers=headers,
            json={
                "name": "Live Docker Smart Complex",
                "address": "Toshkent sh., Yunusobod tumani 12",
                "area_sqm": 8500.0
            },
            timeout=5.0
        )
        assert b_resp.status_code in (200, 201), f"Building error: {b_resp.text}"
        building_id = b_resp.json()["id"]

        # 2. Real Device yaratish
        d_resp = self.session.post(
            f"{BACKEND_BASE_URL}/devices",
            headers=headers,
            json={
                "name": "Chiller Compressor #200",
                "category": "HVAC",
                "building_id": building_id,
                "power_rating_kw": 45.0,
                "target_temp": 21.0
            },
            timeout=5.0
        )
        assert d_resp.status_code in (200, 201), f"Device error: {d_resp.text}"
        device_id = d_resp.json()["id"]
        assert d_resp.json()["is_active"] is True

        # 3. Real Device Toggle ON -> OFF
        toggle_resp = self.session.patch(
            f"{BACKEND_BASE_URL}/devices/{device_id}",
            headers=headers,
            json={"is_active": False, "target_temp": 23.5},
            timeout=5.0
        )
        assert toggle_resp.status_code == 200
        assert toggle_resp.json()["is_active"] is False
        assert toggle_resp.json()["target_temp"] == 23.5

    # ============================================================
    # STEP 4: Real AI Service Microservice (http://localhost:8001)
    # ============================================================
    def test_live_step_4_ai_microservice_predict(self):
        """[Live E2E Step 4] http://localhost:8001/api/ai/predict va recommendations so'rovlari."""
        payload = {
            "building_id": 1,
            "readings_history": [
                {"hour": h, "power_kw": 30.0 + (h % 6), "solar_kw": 18.0 if 10 <= h <= 16 else 0.0}
                for h in range(24)
            ]
        }

        # Predict
        pred_resp = self.session.post(
            f"{AI_SERVICE_BASE_URL}/predict",
            json=payload,
            timeout=5.0
        )
        assert pred_resp.status_code == 200, f"Live AI Predict error: {pred_resp.text}"
        data = pred_resp.json()
        assert len(data["forecast_24h"]) == 24
        assert "RandomForest" in data["model_used"]

        # Recommendations
        rec_resp = self.session.post(
            f"{AI_SERVICE_BASE_URL}/recommendations",
            json=payload,
            timeout=5.0
        )
        assert rec_resp.status_code == 200
        assert len(rec_resp.json()["recommendations"]) > 0

    # ============================================================
    # STEP 5: Real Cluster Health & Summary Checks
    # ============================================================
    def test_live_step_5_cluster_health(self):
        """[Live E2E Step 5] Real Docker salomatlik va summary tekshiruvlari."""
        summary = self.session.get(f"{BACKEND_BASE_URL}/readings/summary", timeout=5.0)
        assert summary.status_code == 200
        assert "current_load_kw" in summary.json()

        health = self.session.get(AI_SERVICE_HEALTH_URL, timeout=5.0)
        assert health.status_code == 200
        assert health.json()["status"] == "healthy"
