"""
backend/tests/test_production_security.py — Production Security Audit Test Suite
==================================================================================
Verifies:
  1. Strict CORS origins filtering (unauthorized origins rejected, allowed domain accepted)
  2. Production HttpOnly refresh token cookie secure=True enforcement
  3. Gitignore secret key & certificate exposure audit
"""
import os
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.config import settings

client = TestClient(app)


class TestProductionSecurityAudit:
    """Pytest suite for Phase 1 Critical Security Audits"""

    def test_cors_origin_validation(self):
        """Verifies CORS headers are returned for allowed domains and blocked/absent for wildcard/unauthorized domains"""
        # Test allowed domain
        allowed_res = client.options(
            "/api/",
            headers={
                "Origin": "https://uzen.uz",
                "Access-Control-Request-Method": "GET"
            }
        )
        assert allowed_res.status_code == 200
        assert allowed_res.headers.get("access-control-allow-origin") == "https://uzen.uz"

        # Test unauthorized domain -> Access-Control-Allow-Origin must NOT match unauthorized origin
        unauthorized_res = client.options(
            "/api/",
            headers={
                "Origin": "https://evil-attacker-domain.com",
                "Access-Control-Request-Method": "GET"
            }
        )
        allow_origin = unauthorized_res.headers.get("access-control-allow-origin")
        assert allow_origin != "https://evil-attacker-domain.com"
        assert allow_origin != "*"

    def test_secure_cookie_flag_in_production(self, monkeypatch):
        """Verifies refresh_token cookie has secure=True when ENVIRONMENT='production'"""
        monkeypatch.setattr(settings, "ENVIRONMENT", "production")

        # Create user in database
        from app.db.session import SessionLocal
        from app.models.user import User
        from app.core.security import get_password_hash

        db = SessionLocal()
        try:
            user = db.query(User).filter(User.email == "sec_test@uzen.uz").first()
            if not user:
                user = User(
                    email="sec_test@uzen.uz",
                    hashed_password=get_password_hash("Password123!"),
                    full_name="Security Test User",
                    role="admin"
                )
                db.add(user)
                db.commit()
        finally:
            db.close()
        
        # Test login
        login_res = client.post(
            "/api/auth/login",
            data={"username": "sec_test@uzen.uz", "password": "Password123!"}
        )
        assert login_res.status_code == 200
        
        # Verify set-cookie header contains 'secure' attribute
        set_cookie = login_res.headers.get("set-cookie", "")
        assert "refresh_token=" in set_cookie
        assert "httponly" in set_cookie.lower()
        assert "secure" in set_cookie.lower()

    def test_gitignore_contains_secret_and_ssl_rules(self):
        """Verifies .gitignore blocks .env, *.pem, *.key, venv and *.db files"""
        project_root = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
        gitignore_path = os.path.join(project_root, ".gitignore")
        
        assert os.path.exists(gitignore_path), ".gitignore file must exist in project root!"
        
        with open(gitignore_path, "r", encoding="utf-8") as f:
            content = f.read()

        assert ".env" in content
        assert "*.pem" in content
        assert "*.key" in content
        assert "venv/" in content
        assert "*.db" in content
