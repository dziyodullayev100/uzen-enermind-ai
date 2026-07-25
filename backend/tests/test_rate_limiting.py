"""
backend/tests/test_rate_limiting.py — SlowAPI Rate Limiting Test Suite
========================================================================
Verifies:
  1. First 5 login attempts per IP per minute pass (HTTP 200 or 400 Bad Request)
  2. 6th consecutive login attempt is blocked with HTTP 429 Too Many Requests
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.rate_limit import limiter

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_limiter_state():
    """Resets slowapi rate limiter memory before running test"""
    limiter.reset()
    yield
    limiter.reset()


class TestRateLimitingAudit:
    """Pytest suite for slowapi login rate limiting"""

    def test_login_rate_limit_exceeded_returns_429(self):
        """Verifies 6th login request within 1 minute returns HTTP 429 Too Many Requests"""
        login_payload = {"username": "rate_limit_user@uzen.uz", "password": "WrongPassword123!"}

        # Send 5 requests (Limit: 5/minute)
        for i in range(5):
            res = client.post("/api/auth/login", data=login_payload)
            assert res.status_code in [200, 400], f"Attempt {i+1} failed with unexpected status {res.status_code}"

        # 6th attempt MUST trigger 429 Too Many Requests
        rate_limited_res = client.post("/api/auth/login", data=login_payload)
        assert rate_limited_res.status_code == 429, f"Expected HTTP 429 Too Many Requests, got {rate_limited_res.status_code}"
        
        # Verify 429 error details
        body = rate_limited_res.json()
        assert "error" in body or "detail" in body
