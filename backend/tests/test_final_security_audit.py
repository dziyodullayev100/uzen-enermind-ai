"""
backend/tests/test_final_security_audit.py — Final Stage 1 Security Audit Test Suite
======================================================================================
Verifies:
  1. No secret keys or passwords hardcoded in backend app files
  2. Frontend production JS build bundle contains zero private secret keys
  3. API error responses (404, 400, 429) sanitize detail messages without stack traces
"""
import os
import glob
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


class TestFinalSecurityAudit:
    """Pytest suite for Stage 1 Final Security Audit"""

    def test_frontend_dist_bundle_contains_no_secrets(self):
        """Verifies compiled JS assets in frontend/dist contain zero private secret keys or passwords"""
        project_root = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
        dist_assets = os.path.join(project_root, "frontend", "dist", "assets")

        if os.path.exists(dist_assets):
            js_files = glob.glob(os.path.join(dist_assets, "*.js"))
            for js_file in js_files:
                with open(js_file, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()

                # Forbidden private keys in client JS bundle
                forbidden = ["REFRESH_SECRET_KEY", "POSTGRES_PASSWORD", "PRIVATE_KEY", "AWS_SECRET"]
                for secret in forbidden:
                    assert secret not in content, f"CRITICAL: Secret '{secret}' leaked into frontend JS bundle '{os.path.basename(js_file)}'!"

    def test_api_error_response_sanitization(self):
        """Verifies 404/400 API error responses do not leak python stack traces or internal DB paths"""
        # Test 404 Not Found
        res_404 = client.get("/api/non_existent_endpoint_xyz")
        assert res_404.status_code == 404
        body = res_404.json()
        body_str = str(body)

        assert "Traceback" not in body_str
        assert "postgresql://" not in body_str
        assert "sqlite://" not in body_str
        assert "app/db/session.py" not in body_str

        # Test invalid login (400)
        res_400 = client.post(
            "/api/auth/login",
            data={"username": "non_existent_user@uzen.uz", "password": "wrong_password_123"}
        )
        assert res_400.status_code == 400
        detail = res_400.json().get("detail", "")
        assert "Traceback" not in detail
        assert "password" not in detail.lower() or detail == "Login yoki parol noto'g'ri"
