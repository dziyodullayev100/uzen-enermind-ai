"""
MODUL 6 — XAVFSIZLIK VA YUKLAMA (LOAD) TESTLARI
EnerMind AI (UZEN)

1. Security Leak Audit:
   .env dagi SECRET_KEY va DATABASE_URL kabi maxfiy kalitlar
   hech qanday API response, error detail, openapi spec yoki endpoint da oshkor bo'lmasligi.

2. Load Test (50 Parallel Workers):
   ThreadPoolExecutor orqali 50 ta parallel so'rov yuborib (har bir worker alohida client bilan),
   o'rtacha latensiya, P95 latensiya va xatolik foizini o'lchash.
"""

import time
import pytest
import sys
import importlib.util
from concurrent.futures import ThreadPoolExecutor, as_completed
from fastapi.testclient import TestClient

import app.db.session as _session_module
from app.main import app as backend_app
from app.config import settings
from app.models.user import User
from app.core.security import create_access_token, get_password_hash

# AI Service import
ai_dir = "d:\\UZEN\\ai_service"
sys.path.insert(0, ai_dir)
spec = importlib.util.spec_from_file_location("ai_app_main", f"{ai_dir}\\app\\main.py")
ai_main_mod = importlib.util.module_from_spec(spec)
sys.modules["ai_app_main"] = ai_main_mod
spec.loader.exec_module(ai_main_mod)
ai_app = ai_main_mod.app
if ai_dir in sys.path:
    sys.path.remove(ai_dir)


class TestSecuritySecretLeakage:
    """.env maxfiy qiymatlari sirqib chiqmasligini audit qiluvchi testlar."""

    @pytest.fixture(autouse=True)
    def setup_client(self):
        def override_get_db():
            session = _session_module.SessionLocal()
            try:
                yield session
            finally:
                session.close()

        from app.core.deps import get_db
        backend_app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(backend_app)
        self.ai_client = TestClient(ai_app)
        yield
        backend_app.dependency_overrides.clear()

    def test_secret_key_never_exposed_in_openapi_spec(self):
        """[Security Audit] OpenAPI/Swagger specs maxfiy kalitni oshkor qilmasligi."""
        resp = self.client.get("/openapi.json")
        assert resp.status_code == 200
        content = resp.text
        assert settings.SECRET_KEY not in content, "KRITIK XAVFSIZLIK: SECRET_KEY openapi.json da chiqib qolgan!"
        assert settings.DATABASE_URL not in content, "KRITIK XAVFSIZLIK: DATABASE_URL openapi.json da chiqib qolgan!"

    def test_secret_key_never_exposed_in_404_or_500_errors(self):
        """[Security Audit] Noto'g'ri so'rovlar yoki xatoliklarda maxfiy kalitlar oshkor bo'lmasligi."""
        invalid_endpoints = [
            "/api/nonexistent_route_xyz",
            "/api/buildings/999999",
            "/api/devices/invalid_id_string",
        ]
        for url in invalid_endpoints:
            resp = self.client.get(url)
            text = resp.text
            assert settings.SECRET_KEY not in text
            assert settings.DATABASE_URL not in text

    def test_secret_key_not_in_root_or_docs(self):
        """[Security Audit] Root va /docs sahifalarida maxfiy qiymatlar yo'qligi."""
        for path in ["/", "/docs", "/health"]:
            b_resp = self.client.get(path)
            assert settings.SECRET_KEY not in b_resp.text
            assert settings.DATABASE_URL not in b_resp.text
            ai_resp = self.ai_client.get(path)
            assert settings.SECRET_KEY not in ai_resp.text
            assert settings.DATABASE_URL not in ai_resp.text


class TestParallelLoadPerformance:
    """50 ta parallel worker bilan yuklama sinovi."""

    @pytest.fixture(autouse=True)
    def setup_user_and_token(self):
        """User ni yaratadi va token beradi."""
        db = _session_module.SessionLocal()
        user = db.query(User).filter(User.email == "load_test_user@uzen.uz").first()
        if not user:
            user = User(
                email="load_test_user@uzen.uz",
                hashed_password=get_password_hash("LoadPass123!"),
                role="admin"
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        user_id = user.id
        db.close()

        self.token = create_access_token(subject=user_id)
        self.headers = {"Authorization": f"Bearer {self.token}"}

    def _make_worker_request(self, req_id: int):
        """Har bir worker alohida TestClient yaratib, xavfsiz parallel so'rov yuboradi."""
        def override_get_db():
            session = _session_module.SessionLocal()
            try:
                yield session
            finally:
                session.close()

        from app.core.deps import get_db
        backend_app.dependency_overrides[get_db] = override_get_db

        b_client = TestClient(backend_app)
        a_client = TestClient(ai_app)

        start = time.perf_counter()
        try:
            if req_id % 3 == 0:
                resp = b_client.get("/api/auth/me", headers=self.headers)
            elif req_id % 3 == 1:
                resp = b_client.get("/api/readings/summary", headers=self.headers)
            else:
                payload = {
                    "building_id": 1,
                    "readings_history": [{"hour": h, "power_kw": 20.0 + (h % 3)} for h in range(24)]
                }
                resp = a_client.post("/api/ai/predict", json=payload)
            status = resp.status_code
        except Exception:
            status = 500

        latency_ms = (time.perf_counter() - start) * 1000
        return req_id, status, latency_ms

    def test_50_parallel_requests_load_test(self):
        """[Load Test] 50 ta bir vaqtdagi parallel so'rov (Concurrency limit test)."""
        workers = 50
        results = []

        start_time = time.perf_counter()
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = [executor.submit(self._make_worker_request, i) for i in range(workers)]
            for future in as_completed(futures):
                results.append(future.result())

        total_duration_s = time.perf_counter() - start_time

        statuses = [r[1] for r in results]
        latencies = [r[2] for r in results]

        successful = [s for s in statuses if s in (200, 201)]
        failed = [s for s in statuses if s not in (200, 201)]

        error_rate = (len(failed) / workers) * 100
        avg_latency = sum(latencies) / len(latencies)
        min_latency = min(latencies)
        max_latency = max(latencies)
        p95_latency = sorted(latencies)[int(workers * 0.95) - 1]
        rps = workers / total_duration_s

        print(f"\n================ LOAD TEST RESULTS ================")
        print(f"Parallel Workers : {workers}")
        print(f"Total Duration   : {total_duration_s:.3f} s")
        print(f"Throughput (RPS) : {rps:.1f} req/sec")
        print(f"Successful Req   : {len(successful)} ({100 - error_rate:.1f}%)")
        print(f"Failed Req       : {len(failed)} ({error_rate:.1f}%)")
        print(f"Min Latency      : {min_latency:.2f} ms")
        print(f"Avg Latency      : {avg_latency:.2f} ms")
        print(f"P95 Latency      : {p95_latency:.2f} ms")
        print(f"Max Latency      : {max_latency:.2f} ms")
        print(f"===================================================\n")

        assert error_rate == 0.0, f"Load testda xatolik yuz berdi: {len(failed)} ta so'rov muvaffaqiyatsiz"
        assert avg_latency < 1000.0, f"O'rtacha latensiya o'ta yuqori: {avg_latency:.2f} ms"

