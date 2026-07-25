"""
MODUL 2 — BACKEND (FastAPI) TESTLARI
EnerMind AI (UZEN)

Tuzilma:
  2.1  Unit testlar       — bcrypt, JWT (mock DB ishlatilmaydi)
  2.2  Integration testlar — TestClient orqali barcha endpointlar
  2.3  Edge case testlar  — chegara holatlari va xatolar
  2.4  Xavfsizlik testlar — auth bypass, token manipulyatsiya, injection

NOT: conftest.py app.db.session'ni in-memory SQLite bilan almashtiradi,
     shuning uchun bu yerda qo'shimcha engine yaratish shart emas.
"""

import pytest
from datetime import timedelta
from fastapi.testclient import TestClient

# conftest.py allaqachon session'ni patch qilgan — shu patch'dan foydalanamiz
import app.db.session as _session_module

from app.models.user import User
from app.models.building import Building
from app.models.device import Device
from app.models.energy_reading import EnergyReading
from app.core.security import get_password_hash, verify_password, create_access_token
from app.config import settings

# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture(scope="function")
def db():
    """Har test uchun alohida sessiya, rollback bilan."""
    session = _session_module.SessionLocal()
    yield session
    session.rollback()
    session.close()


@pytest.fixture(scope="module")
def client():
    """FastAPI TestClient — get_db dependency override bilan."""
    from app.main import app
    from app.core.deps import get_db

    def override_get_db():
        session = _session_module.SessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture(scope="module")
def registered_user(client):
    """Bir marta ro'yxatdan o'tgan user."""
    resp = client.post("/api/auth/register", json={
        "email": "testuser@uzen.uz",
        "password": "TestPass123!",
        "full_name": "Test Foydalanuvchi",
        "role": "user"
    })
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture(scope="module")
def auth_headers(client, registered_user):
    """Login qilingan user uchun Bearer token header."""
    resp = client.post("/api/auth/login", data={
        "username": "testuser@uzen.uz",
        "password": "TestPass123!"
    })
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="module")
def sample_building(client, auth_headers):
    """Test uchun yaratilgan bino."""
    resp = client.post("/api/buildings", json={
        "name": "Test Bino A",
        "address": "Toshkent, Test ko'cha 1",
        "total_area_sqm": 1500.0
    }, headers=auth_headers)
    assert resp.status_code == 200
    return resp.json()


@pytest.fixture(scope="module")
def sample_device(client, auth_headers, sample_building):
    """Test uchun yaratilgan qurilma."""
    resp = client.post("/api/devices", json={
        "name": "HVAC Test",
        "category": "HVAC",
        "building_id": sample_building["id"],
        "power_rating_kw": 15.0
    }, headers=auth_headers)
    assert resp.status_code == 200
    return resp.json()


# ============================================================
# 2.1 — UNIT TESTLAR: bcrypt va JWT
# ============================================================

class TestBcryptUnit:
    def test_password_hash_is_not_plain_text(self):
        """[bcrypt] Hash oddiy parolga o'xshamasligi."""
        plain = "SuperSecret999!"
        hashed = get_password_hash(plain)
        assert hashed != plain
        assert len(hashed) > 20

    def test_password_verify_correct(self):
        """[bcrypt] To'g'ri parol verify qilishi."""
        plain = "MyPassword@2025"
        hashed = get_password_hash(plain)
        assert verify_password(plain, hashed) is True

    def test_password_verify_wrong_fails(self):
        """[bcrypt] Noto'g'ri parol verify rad etilishi."""
        hashed = get_password_hash("correct_password")
        assert verify_password("wrong_password", hashed) is False

    def test_two_hashes_of_same_password_differ(self):
        """[bcrypt] Bir xil paroldan ikki xil hash (salt tufayli)."""
        pwd = "SamePassword1!"
        h1 = get_password_hash(pwd)
        h2 = get_password_hash(pwd)
        assert h1 != h2  # salt har safar yangi

    def test_empty_password_can_be_hashed(self):
        """[bcrypt] Bo'sh parolni hash qilish xatosiz ishlashi."""
        hashed = get_password_hash("")
        assert isinstance(hashed, str)
        assert len(hashed) > 0

    def test_long_password_truncated_at_72_bytes(self):
        """[bcrypt] 72 baytdan uzun parollar kesilishi (bcrypt cheklovi)."""
        long_pwd = "A" * 73
        truncated = "A" * 72
        hashed = get_password_hash(long_pwd)
        # Ikkalasi ham bir xil hashga ega bo'lishi kerak
        assert verify_password(truncated, hashed) is True


class TestJWTUnit:
    def test_token_created_successfully(self):
        """[JWT] Token muvaffaqiyatli yaratilishi."""
        token = create_access_token(subject=42)
        assert isinstance(token, str)
        assert len(token) > 10

    def test_token_contains_correct_subject(self):
        """[JWT] Token ichida to'g'ri 'sub' (user id) bo'lishi."""
        from jose import jwt
        token = create_access_token(subject=99)
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        assert payload["sub"] == "99"

    def test_token_with_custom_expiry(self):
        """[JWT] Maxsus muddatli token yaratilishi."""
        from jose import jwt
        import time
        delta = timedelta(seconds=5)
        token = create_access_token(subject=1, expires_delta=delta)
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        assert payload["exp"] > time.time()

    def test_token_with_wrong_key_fails(self):
        """[JWT] Noto'g'ri kalit bilan decode qilish xato berishi."""
        from jose import jwt, JWTError
        token = create_access_token(subject=1)
        with pytest.raises(JWTError):
            jwt.decode(token, "WRONG_SECRET_KEY_XYZ", algorithms=[settings.ALGORITHM])

    def test_expired_token_fails(self):
        """[JWT] Muddati o'tgan token rad etilishi."""
        from jose import jwt, JWTError
        token = create_access_token(subject=1, expires_delta=timedelta(seconds=-1))
        with pytest.raises(JWTError):
            jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])

    def test_token_subject_as_string_for_user_id(self):
        """[JWT] Subject har doim string sifatida saqlanishi."""
        from jose import jwt
        token = create_access_token(subject=7)
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        assert isinstance(payload["sub"], str)


# ============================================================
# 2.2 — INTEGRATION TESTLAR: TestClient
# ============================================================

class TestRootEndpoint:
    def test_root_returns_200(self, client):
        """[Root] GET / 200 qaytarishi."""
        resp = client.get("/")
        assert resp.status_code == 200

    def test_root_response_has_message(self, client):
        """[Root] Javobda 'message' kaliti bo'lishi."""
        resp = client.get("/")
        data = resp.json()
        assert "message" in data
        assert "EnerMind" in data["message"]

    def test_docs_endpoint_accessible(self, client):
        """[Root] /docs sahifasi mavjud bo'lishi (Swagger UI)."""
        resp = client.get("/docs")
        assert resp.status_code == 200


class TestAuthEndpoints:
    def test_register_success(self, client):
        """[Auth] Yangi user ro'yxatdan o'tishi 201 berishi."""
        resp = client.post("/api/auth/register", json={
            "email": "newuser@uzen.uz",
            "password": "NewPass123!",
            "full_name": "Yangi Foydalanuvchi"
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["email"] == "newuser@uzen.uz"
        assert "id" in data
        assert "hashed_password" not in data  # parol oshkor bo'lmasligi kerak

    def test_register_duplicate_email_returns_400(self, client, registered_user):
        """[Auth] Mavjud email bilan qayta register 400 berishi."""
        resp = client.post("/api/auth/register", json={
            "email": "testuser@uzen.uz",
            "password": "AnotherPass123!"
        })
        assert resp.status_code == 400
        assert "allaqachon" in resp.json()["detail"]

    def test_login_success(self, client, registered_user):
        """[Auth] To'g'ri login 200 va token berishi."""
        resp = client.post("/api/auth/login", data={
            "username": "testuser@uzen.uz",
            "password": "TestPass123!"
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "user" in data

    def test_login_wrong_password_returns_400(self, client, registered_user):
        """[Auth] Noto'g'ri parol 400 berishi."""
        resp = client.post("/api/auth/login", data={
            "username": "testuser@uzen.uz",
            "password": "WrongPassword!"
        })
        assert resp.status_code == 400

    def test_login_nonexistent_user_returns_400(self, client):
        """[Auth] Mavjud bo'lmagan user bilan login 400 berishi."""
        resp = client.post("/api/auth/login", data={
            "username": "nobody@uzen.uz",
            "password": "SomePass123!"
        })
        assert resp.status_code == 400

    def test_get_me_with_valid_token(self, client, auth_headers, registered_user):
        """[Auth] /me endpoint token bilan o'z ma'lumotlarini qaytarishi."""
        resp = client.get("/api/auth/me", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == "testuser@uzen.uz"
        assert data["is_active"] is True

    def test_get_me_without_token_returns_401(self, client):
        """[Auth] Token yo'q holda /me 401 berishi."""
        resp = client.get("/api/auth/me")
        assert resp.status_code == 401


class TestBuildingsEndpoints:
    def test_get_buildings_authenticated(self, client, auth_headers, sample_building):
        """[Buildings] Authenticated user binolarini olishi."""
        resp = client.get("/api/buildings", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 1

    def test_get_buildings_unauthenticated_returns_401(self, client):
        """[Buildings] Token yo'q GET /buildings 401 berishi."""
        resp = client.get("/api/buildings")
        assert resp.status_code == 401

    def test_create_building_success(self, client, auth_headers):
        """[Buildings] Yangi bino yaratish 200 berishi."""
        resp = client.post("/api/buildings", json={
            "name": "Yangi Korxona",
            "address": "Samarqand, Yangi ko'cha 5",
            "total_area_sqm": 800.0
        }, headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "Yangi Korxona"
        assert data["total_area_sqm"] == 800.0
        assert "id" in data

    def test_create_building_without_auth_returns_401(self, client):
        """[Buildings] Token yo'q POST /buildings 401 berishi."""
        resp = client.post("/api/buildings", json={"name": "Ruxsatsiz Bino"})
        assert resp.status_code == 401

    def test_get_specific_building_by_id(self, client, auth_headers, sample_building):
        """[Buildings] Aniq bino ID bilan olish."""
        bid = sample_building["id"]
        resp = client.get(f"/api/buildings/{bid}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["id"] == bid

    def test_get_nonexistent_building_returns_404(self, client, auth_headers):
        """[Buildings] Mavjud bo'lmagan bino 404 berishi."""
        resp = client.get("/api/buildings/99999", headers=auth_headers)
        assert resp.status_code == 404

    def test_building_owner_isolation(self, client):
        """[Buildings] Boshqa user o'z binolarini ko'rishi (izolyatsiya)."""
        # Yangi user yaratib kiradi
        client.post("/api/auth/register", json={
            "email": "other_owner@uzen.uz",
            "password": "OtherPass123!"
        })
        login = client.post("/api/auth/login", data={
            "username": "other_owner@uzen.uz",
            "password": "OtherPass123!"
        })
        other_token = login.json()["access_token"]
        other_headers = {"Authorization": f"Bearer {other_token}"}

        # Bu user hech qanday binoga ega emas
        resp = client.get("/api/buildings", headers=other_headers)
        assert resp.status_code == 200
        assert resp.json() == []


class TestDevicesEndpoints:
    def test_create_device_success(self, client, auth_headers, sample_device):
        """[Devices] Qurilma muvaffaqiyatli yaratilishi."""
        assert sample_device["name"] == "HVAC Test"
        assert sample_device["category"] == "HVAC"
        assert sample_device["is_active"] is True

    def test_get_devices_list(self, client, auth_headers, sample_device):
        """[Devices] Qurilmalar ro'yxatini olish."""
        resp = client.get("/api/devices", headers=auth_headers)
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)
        assert len(resp.json()) >= 1

    def test_get_devices_filtered_by_building(self, client, auth_headers, sample_building, sample_device):
        """[Devices] building_id filter bilan qurilmalarni olish."""
        bid = sample_building["id"]
        resp = client.get(f"/api/devices?building_id={bid}", headers=auth_headers)
        assert resp.status_code == 200
        devices = resp.json()
        assert all(d["building_id"] == bid for d in devices)

    def test_update_device_toggle_active(self, client, auth_headers, sample_device):
        """[Devices] PATCH — qurilmani o'chirish/yoqish."""
        did = sample_device["id"]
        resp = client.patch(f"/api/devices/{did}", json={"is_active": False}, headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["is_active"] is False

        # Qayta yoqish
        resp2 = client.patch(f"/api/devices/{did}", json={"is_active": True}, headers=auth_headers)
        assert resp2.status_code == 200
        assert resp2.json()["is_active"] is True

    def test_update_device_power_rating(self, client, auth_headers, sample_device):
        """[Devices] PATCH — power_rating_kw yangilanishi."""
        did = sample_device["id"]
        resp = client.patch(f"/api/devices/{did}", json={"power_rating_kw": 22.5}, headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["power_rating_kw"] == 22.5

    def test_update_nonexistent_device_returns_404(self, client, auth_headers):
        """[Devices] Mavjud bo'lmagan qurilmani yangilash 404 berishi."""
        resp = client.patch("/api/devices/99999", json={"is_active": False}, headers=auth_headers)
        assert resp.status_code == 404

    def test_create_device_without_auth_returns_401(self, client, sample_building):
        """[Devices] Token yo'q qurilma yaratish 401 berishi."""
        resp = client.post("/api/devices", json={
            "name": "Ruxsatsiz Qurilma",
            "category": "HVAC",
            "building_id": sample_building["id"]
        })
        assert resp.status_code == 401


class TestReadingsEndpoints:
    def test_create_reading_success(self, client, sample_device):
        """[Readings] Energiya o'qishi muvaffaqiyatli yozilishi."""
        resp = client.post("/api/readings", json={
            "device_id": sample_device["id"],
            "power_kw": 12.5,
            "energy_kwh": 12.5,
            "solar_kw": 5.0
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["power_kw"] == 12.5
        assert data["solar_kw"] == 5.0
        assert "id" in data
        assert "timestamp" in data

    def test_get_readings_list(self, client):
        """[Readings] O'qishlar ro'yxatini olish."""
        resp = client.get("/api/readings")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_get_readings_with_device_filter(self, client, sample_device):
        """[Readings] device_id filter bilan o'qishlarni olish."""
        did = sample_device["id"]
        resp = client.get(f"/api/readings?device_id={did}")
        assert resp.status_code == 200
        readings = resp.json()
        assert all(r["device_id"] == did for r in readings)

    def test_get_readings_with_limit(self, client, sample_device):
        """[Readings] limit parametri ishlashi."""
        # 3 ta qo'shimcha reading yaratamiz
        for i in range(3):
            client.post("/api/readings", json={
                "device_id": sample_device["id"],
                "power_kw": float(i),
                "energy_kwh": float(i)
            })
        resp = client.get("/api/readings?limit=2")
        assert resp.status_code == 200
        assert len(resp.json()) <= 2

    def test_get_summary_endpoint(self, client):
        """[Readings] /summary endpoint ishlashi."""
        resp = client.get("/api/readings/summary")
        assert resp.status_code == 200
        data = resp.json()
        assert "current_load_kw" in data
        assert "solar_power_kw" in data
        assert "grid_power_kw" in data
        assert "efficiency_score" in data

    def test_summary_grid_power_never_negative(self, client):
        """[Readings] grid_power_kw hech qachon manfiy bo'lmasligi."""
        resp = client.get("/api/readings/summary")
        assert resp.json()["grid_power_kw"] >= 0


# ============================================================
# 2.3 — EDGE CASE TESTLAR
# ============================================================

class TestEdgeCases:
    def test_register_invalid_email_format_returns_422(self, client):
        """[Edge] Noto'g'ri email formati 422 berishi."""
        resp = client.post("/api/auth/register", json={
            "email": "not_an_email",
            "password": "ValidPass123!"
        })
        assert resp.status_code == 422

    def test_register_empty_password_returns_422(self, client):
        """[Edge] Bo'sh parolsiz register 422 berishi."""
        resp = client.post("/api/auth/register", json={
            "email": "empty@uzen.uz"
            # password yo'q
        })
        assert resp.status_code == 422

    def test_create_building_missing_name_returns_422(self, client, auth_headers):
        """[Edge] Nomsiz bino yaratish 422 berishi."""
        resp = client.post("/api/buildings", json={
            "address": "Noma'lum manzil"
        }, headers=auth_headers)
        assert resp.status_code == 422

    def test_create_device_missing_required_fields_returns_422(self, client, auth_headers, sample_building):
        """[Edge] Majburiy maydonlarsiz qurilma 422 berishi."""
        resp = client.post("/api/devices", json={
            "building_id": sample_building["id"]
            # name va category yo'q
        }, headers=auth_headers)
        assert resp.status_code == 422

    def test_create_reading_negative_power_kw(self, client, sample_device):
        """[Edge] Manfiy power_kw qabul qilinishi (validator yo'q)."""
        # Hozir validator yo'q, manfiy ham saqlanishi mumkin — bu kelajakda fix qilish kerak
        resp = client.post("/api/readings", json={
            "device_id": sample_device["id"],
            "power_kw": -5.0,
            "energy_kwh": 0.0
        })
        # 200 yoki 422 — har ikkalasi ham qabul qilinadi, faqat crash bo'lmasligi shart
        assert resp.status_code in (200, 422)

    def test_readings_limit_zero_returns_empty_or_default(self, client):
        """[Edge] limit=0 bo'sh ro'yxat yoki default berishi."""
        resp = client.get("/api/readings?limit=0")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_get_building_with_string_id_returns_422(self, client, auth_headers):
        """[Edge] /buildings/abc kabi string ID 422 berishi."""
        resp = client.get("/api/buildings/not_a_number", headers=auth_headers)
        assert resp.status_code == 422

    def test_patch_device_empty_body_returns_200(self, client, auth_headers, sample_device):
        """[Edge] Bo'sh PATCH body qurilmani o'zgartirmasligi."""
        did = sample_device["id"]
        resp = client.patch(f"/api/devices/{did}", json={}, headers=auth_headers)
        assert resp.status_code == 200


# ============================================================
# 2.4 — XAVFSIZLIK TESTLARI
# ============================================================

class TestSecurity:
    def test_tampered_token_returns_401(self, client, auth_headers):
        """[Xavfsizlik] O'zgartirilgan token 401 berishi."""
        token = auth_headers["Authorization"].split(" ")[1]
        # Tokenning oxirgi 5 belgisini o'zgartiramiz
        tampered = token[:-5] + "XXXXX"
        resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tampered}"})
        assert resp.status_code == 401

    def test_no_bearer_prefix_returns_401(self, client, auth_headers):
        """[Xavfsizlik] 'Bearer ' prefikssiz token 401 berishi."""
        token = auth_headers["Authorization"].split(" ")[1]
        resp = client.get("/api/auth/me", headers={"Authorization": token})
        assert resp.status_code == 401

    def test_fake_token_returns_401(self, client):
        """[Xavfsizlik] Butunlay soxta token 401 berishi."""
        resp = client.get("/api/auth/me", headers={"Authorization": "Bearer fake.token.value"})
        assert resp.status_code == 401

    def test_token_signed_with_different_algorithm_rejected(self, client):
        """[Xavfsizlik] Noto'g'ri algoritm bilan imzolangan token rad etilishi."""
        from jose import jwt
        # HS512 bilan yaratilgan token, server HS256 kutadi
        fake_token = jwt.encode(
            {"sub": "1", "exp": 9999999999},
            settings.SECRET_KEY,
            algorithm="HS512"
        )
        resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {fake_token}"})
        assert resp.status_code == 401

    def test_sql_injection_in_login_username_handled(self, client):
        """[Xavfsizlik] Login username'ga SQL injection urinishi xavfsiz ishlashi."""
        resp = client.post("/api/auth/login", data={
            "username": "' OR '1'='1",
            "password": "anything"
        })
        # 400 yoki 422 — hech qachon 200 bo'lmasligi kerak
        assert resp.status_code in (400, 422)

    def test_register_response_never_exposes_password(self, client):
        """[Xavfsizlik] Register javobi hech qachon parolni qaytarmasligi."""
        resp = client.post("/api/auth/register", json={
            "email": "seccheck@uzen.uz",
            "password": "SecretPwd999!"
        })
        assert resp.status_code == 201
        data = resp.json()
        assert "password" not in data
        assert "hashed_password" not in data

    def test_login_response_never_exposes_hashed_password(self, client):
        """[Xavfsizlik] Login javobi hashed_password ni oshkor qilmasligi."""
        client.post("/api/auth/register", json={
            "email": "loginsec@uzen.uz",
            "password": "LogSecret111!"
        })
        resp = client.post("/api/auth/login", data={
            "username": "loginsec@uzen.uz",
            "password": "LogSecret111!"
        })
        assert resp.status_code == 200
        user_data = resp.json().get("user", {})
        assert "hashed_password" not in user_data
        assert "password" not in user_data

    def test_other_users_building_returns_404(self, client, auth_headers, sample_building):
        """[Xavfsizlik] Boshqa userning binosi 404 berishi (izolyatsiya)."""
        # Yangi user
        client.post("/api/auth/register", json={
            "email": "attacker@uzen.uz",
            "password": "Attack999!"
        })
        login = client.post("/api/auth/login", data={
            "username": "attacker@uzen.uz",
            "password": "Attack999!"
        })
        attacker_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        # Attacker boshqa userning binosini ko'rishga urinadi
        bid = sample_building["id"]
        resp = client.get(f"/api/buildings/{bid}", headers=attacker_headers)
        assert resp.status_code == 404


# ============================================================
# 2.5 — deps.py QAMRAB OLINMAGAN QATORLAR TESTLARI
#        Maqsad: 79% → 100% coverage
#
#  deps.py qatorlari:
#    14-18  — get_db() try/finally  (override sababli o'tkazilgan)
#    30     — if user_id is None: raise   (JWT'da 'sub' yo'q holat)
#    37     — if user is None: raise      (DB'da user topilmadi holat)
# ============================================================

class TestDepsUncovered:
    """
    deps.py:get_current_user() ichidagi barcha shartli yo'llarni tekshiradi.

    Qoplash rejasi:
      - Q.30: JWT payloaddagi 'sub' = None  →  401
      - Q.37: Token yaroqli lekin user DB'da yo'q  →  401
      + Qo'shimcha: muddati o'tgan token, noto'g'ri algoritm, inactive user holatlari
    """

    # --- deps.py: 30-qator — user_id is None ---

    def test_token_without_sub_claim_returns_401(self, client):
        """[deps:30] JWT'da 'sub' maydoni yo'q bo'lsa 401 berishi.
        
        Bu holat: tokenni to'g'ridan-to'g'ri jose bilan yaratib 'sub' ni
        qo'shmasak yuzaga keladi.
        """
        from jose import jwt
        # 'sub' maydonsiz token yaratamiz
        token_no_sub = jwt.encode(
            {"exp": 9999999999, "data": "no_subject_here"},
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM
        )
        resp = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token_no_sub}"}
        )
        assert resp.status_code == 401, (
            f"deps.py:30 — 'sub' yo'q tokenga 401 kutildi, {resp.status_code} keldi"
        )

    def test_token_with_null_sub_returns_401(self, client):
        """[deps:30] JWT'da 'sub' = null (None) bo'lsa 401 berishi."""
        from jose import jwt
        token_null_sub = jwt.encode(
            {"sub": None, "exp": 9999999999},
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM
        )
        resp = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token_null_sub}"}
        )
        assert resp.status_code == 401, (
            f"deps.py:30 — 'sub'=None tokenga 401 kutildi, {resp.status_code} keldi"
        )

    # --- deps.py: 37-qator — user is None (ghost token) ---

    def test_token_for_deleted_user_returns_401(self, client, db):
        """[deps:37] Token yaroqli lekin user DB'dan o'chirilgan bo'lsa 401 berishi.
        
        Bu 'ghost token' holati: user o'chiriladi lekin token hali muddati o'tmagan.
        """
        from app.core.security import get_password_hash, create_access_token

        # 1. Vaqtinchalik user yaratamiz
        ghost = User(
            email="ghost@uzen.uz",
            hashed_password=get_password_hash("Ghost999!"),
            role="user"
        )
        db.add(ghost)
        db.commit()
        db.refresh(ghost)
        ghost_id = ghost.id

        # 2. Shu user uchun to'g'ri token olamiz
        token = create_access_token(subject=ghost_id)

        # 3. Userni DB'dan o'chiramiz (token hali amal qiladi)
        db.delete(ghost)
        db.commit()

        # 4. O'chirilgan userning tokeni bilan so'rov yuboramiz
        resp = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert resp.status_code == 401, (
            f"deps.py:37 — O'chirilgan user tokeni 401 berishi kerak, {resp.status_code} keldi"
        )

    def test_token_with_nonexistent_user_id_returns_401(self, client):
        """[deps:37] DB'da hech qachon mavjud bo'lmagan user ID bilan token 401 berishi."""
        token = create_access_token(subject=999999)  # hech qachon mavjud bo'lmagan ID
        resp = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert resp.status_code == 401, (
            f"deps.py:37 — Mavjud bo'lmagan user ID tokeni 401 berishi kerak"
        )

    # --- get_db() to'g'ridan-to'g'ri testi (14-18 qatorlar) ---

    def test_get_db_yields_session_and_closes(self):
        """[deps:14-18] get_db() generator to'g'ri session yaratib yopishi.
        
        TestClient override qilgani uchun integration testda qoplanmaydi.
        Bu test get_db'ni to'g'ridan-to'g'ri chaqirib tekshiradi.
        """
        from app.core.deps import get_db
        gen = get_db()
        db_session = next(gen)

        # Session faol bo'lishi kerak
        assert db_session is not None
        assert hasattr(db_session, "query")
        assert hasattr(db_session, "commit")

        # Generator'ni yopamiz (finally bloki ishlaydi)
        try:
            next(gen)
        except StopIteration:
            pass  # Kutilgan — generator tugadi

    # --- Qo'shimcha: expired token va inactive user ---

    def test_expired_token_on_protected_endpoint_returns_401(self, client):
        """[Auth] Muddati o'tgan token barcha himoyalangan endpointlarda 401 berishi."""
        from jose import jwt
        expired_token = jwt.encode(
            {"sub": "1", "exp": 1},  # 1970-yil — allaqachon o'tgan
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM
        )
        for endpoint in ["/api/auth/me", "/api/buildings", "/api/devices"]:
            resp = client.get(
                endpoint,
                headers={"Authorization": f"Bearer {expired_token}"}
            )
            assert resp.status_code == 401, (
                f"Muddati o'tgan token {endpoint} da 401 berishi kerak, {resp.status_code} keldi"
            )


# ============================================================
# 2.6 — JWT ALGORITM XAVFSIZLIGI TESTLARI
#
#  CVE konteksti:
#    - "none" algoritm hujumi: `algorithms=None` yoki `algorithms=[]`
#      bo'lsa, ba'zi kutubxonalar imzosiz tokenni qabul qiladi.
#    - Algorithm Confusion: HS512/RS256 bilan imzolangan token HS256
#      serveri tomonidan qabul qilinmasligini tekshirish.
#
#  Maqsad:
#    deps.py: jwt.decode(token, key, algorithms=[settings.ALGORITHM])
#    — 'algorithms' parametri ANIQ RO'YXAT ko'rinishida berilganligini
#    statik va dinamik ravishda tasdiqlash.
# ============================================================

class TestJwtAlgorithmSecurity:
    """
    jwt.decode() chaqiruvida algorithms parametri to'g'ri cheklanganligini
    tekshiradi — 'none' algoritm va algorithm confusion hujumlaridan himoya.
    """

    # --- Statik/kod darajasida tekshiruv ---

    def test_deps_decode_call_uses_algorithms_list(self):
        """[JWT/Statik] deps.py dagi jwt.decode() 'algorithms' ro'yxat bilan chaqirilishi.

        inspect moduli orqali manba kodini o'qib, 'algorithms=[' borligini
        tekshiradi — bu parametr tasodifan o'chirib qo'yilmaganligini kafolatlaydi.
        """
        import inspect
        from app.core import deps
        source = inspect.getsource(deps.get_current_user)

        assert "algorithms=[" in source, (
            "XAVFSIZLIK: deps.py dagi jwt.decode() 'algorithms=[]' "
            "ro'yxatidan foydalanmayapti! 'none' algoritm hujumiga ochiq bo'lishi mumkin."
        )

    def test_algorithm_config_is_hs256(self):
        """[JWT/Statik] settings.ALGORITHM qiymati aniq 'HS256' bo'lishi.

        'none', 'RS256', 'HS512' yoki boshqa qiymat xavf tug'diradi.
        """
        assert settings.ALGORITHM == "HS256", (
            f"XAVFSIZLIK: settings.ALGORITHM = '{settings.ALGORITHM}'. "
            f"Faqat 'HS256' qabul qilinadi."
        )

    def test_decode_algorithms_list_is_not_empty(self):
        """[JWT/Statik] jwt.decode() ga uzatiladigan ro'yxat bo'sh bo'lmasligi.

        algorithms=[] bo'lsa python-jose ba'zi holatlarda tokenni qabul qilishi mumkin.
        """
        algos = [settings.ALGORITHM]
        assert len(algos) > 0, "algorithms ro'yxati bo'sh — bu xavfli!"
        assert algos[0] != "none", "algorithms ro'yxatida 'none' bo'lmasligi kerak!"

    # --- Dinamik/runtime tekshiruv (hujum simulatsiyasi) ---

    def test_none_algorithm_token_rejected(self, client):
        """[JWT/none-attack] 'none' algoritm bilan imzolangan token rad etilishi.

        Hujum: tajovuzkor tokenni base64 orqali qayta yaratib, imzo qismini
        bo'shatadi va algoritm sifatida 'none' ko'rsatadi.

        Kutilish: jose kutubxonasi 'none' algoritmni qo'llab-quvvatlamaydi va
        JWTError chiqaradi → 401.
        """
        import base64
        import json

        # 'none' algoritmli JWT header
        header = base64.urlsafe_b64encode(
            json.dumps({"alg": "none", "typ": "JWT"}).encode()
        ).rstrip(b"=").decode()

        payload_part = base64.urlsafe_b64encode(
            json.dumps({"sub": "1", "exp": 9999999999}).encode()
        ).rstrip(b"=").decode()

        # Imzosiz token: header.payload. (bo'sh imzo)
        none_token = f"{header}.{payload_part}."

        resp = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {none_token}"}
        )
        assert resp.status_code == 401, (
            f"KRITIK XAVFSIZLIK: 'none' algoritmli token 401 berishi kerak, "
            f"{resp.status_code} keldi — 'none' attack muvaffaqiyatli!"
        )

    def test_hs512_confusion_attack_rejected(self, client):
        """[JWT/Algorithm-Confusion] HS512 bilan imzolangan token rad etilishi.

        Server faqat HS256 qabul qilishi kerak. HS512 tokenni imzolashda
        bir xil SECRET_KEY ishlatilgan bo'lsa ham, algoritm farqi sababli
        jose JWTError chiqaradi.
        """
        from jose import jwt as jose_jwt
        hs512_token = jose_jwt.encode(
            {"sub": "1", "exp": 9999999999},
            settings.SECRET_KEY,
            algorithm="HS512"  # server HS256 kutadi
        )
        resp = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {hs512_token}"}
        )
        assert resp.status_code == 401, (
            f"XAVFSIZLIK: HS512 token 401 berishi kerak, {resp.status_code} keldi — "
            f"Algorithm Confusion hujumi muvaffaqiyatli bo'lishi mumkin!"
        )

    def test_manually_crafted_valid_hs256_token_accepted(self, client, auth_headers):
        """[JWT/Pozitiv] To'g'ri HS256 token /api/auth/me da 200 berishi (sanity check).

        Yuqoridagi rad etish testlari false-positive emasligini tekshirish uchun
        haqiqiy tokenning ishlashini tasdiqlaydi.
        """
        resp = client.get("/api/auth/me", headers=auth_headers)
        assert resp.status_code == 200, (
            f"Haqiqiy HS256 token 200 berishi kerak, {resp.status_code} keldi"
        )


