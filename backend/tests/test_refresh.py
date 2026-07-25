"""
tests/test_refresh.py — Refresh Token Feature Tests
===================================================
Tests for:
  1. Unit tests for security.py refresh token functions (creation, decoding, secret key separation, type checking)
  2. Integration tests for /api/auth/login, /api/auth/refresh, /api/auth/logout
  3. Token Rotation & Reuse Detection (revoking all user tokens if an old refresh token is reused)
  4. Cleanup job resilience (cleanup errors never block user login)
"""
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    get_password_hash,
)
from app.models.user import User
from app.models.refresh_token import RefreshToken
from app.db.session import SessionLocal

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_db():
    db = SessionLocal()
    try:
        db.query(RefreshToken).delete()
        db.query(User).filter(User.email.startswith("test_refresh_")).delete()
        db.commit()
    finally:
        db.close()


def _create_test_user(email="test_refresh_user@uzen.uz", password="Password123!"):
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            user = User(
                email=email,
                hashed_password=get_password_hash(password),
                full_name="Refresh Test User",
                role="user",
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        return user.id, email, password
    finally:
        db.close()


class TestRefreshTokenUnit:
    """Unit tests for create_refresh_token and decode_refresh_token"""

    def test_create_refresh_token_structure(self):
        token, jti = create_refresh_token(subject=101)
        assert isinstance(token, str)
        assert isinstance(jti, str)
        assert len(jti) > 10  # UUID string

        payload = decode_refresh_token(token)
        assert payload is not None
        assert payload["sub"] == "101"
        assert payload["type"] == "refresh"
        assert payload["jti"] == jti

    def test_access_token_rejected_as_refresh_token(self):
        access_tok = create_access_token(subject=101)
        # Attempting to decode an access token with decode_refresh_token must return None
        # because secret keys are different and payload.type is "access"
        payload = decode_refresh_token(access_tok)
        assert payload is None

    def test_invalid_refresh_token_returns_none(self):
        payload = decode_refresh_token("invalid.jwt.token")
        assert payload is None


class TestRefreshEndpoints:
    """Integration tests for auth refresh endpoints"""

    def test_login_sets_refresh_cookie_and_db_entry(self):
        user_id, email, password = _create_test_user("test_refresh_login@uzen.uz")

        response = client.post(
            "/api/auth/login",
            data={"username": email, "password": password},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data

        # Check HttpOnly cookie
        assert "refresh_token" in response.cookies
        cookie_val = response.cookies["refresh_token"]

        # Check DB entry
        db = SessionLocal()
        try:
            tokens = db.query(RefreshToken).filter(RefreshToken.user_id == user_id).all()
            assert len(tokens) == 1
            assert tokens[0].revoked is False
            payload = decode_refresh_token(cookie_val)
            assert payload["jti"] == tokens[0].jti
        finally:
            db.close()

    def test_token_rotation_on_refresh(self):
        user_id, email, password = _create_test_user("test_refresh_rotate@uzen.uz")

        # 1. Login to get initial cookies
        login_res = client.post(
            "/api/auth/login",
            data={"username": email, "password": password},
        )
        old_refresh_cookie = login_res.cookies["refresh_token"]

        # 2. Call /api/auth/refresh with old cookie
        client.cookies.set("refresh_token", old_refresh_cookie)
        refresh_res = client.post("/api/auth/refresh")
        assert refresh_res.status_code == 200
        new_data = refresh_res.json()
        assert "access_token" in new_data

        new_refresh_cookie = refresh_res.cookies["refresh_token"]
        assert new_refresh_cookie != old_refresh_cookie

        # 3. Verify DB state: old token is revoked, new token is active
        db = SessionLocal()
        try:
            old_payload = decode_refresh_token(old_refresh_cookie)
            new_payload = decode_refresh_token(new_refresh_cookie)

            old_db = db.query(RefreshToken).filter(RefreshToken.jti == old_payload["jti"]).first()
            new_db = db.query(RefreshToken).filter(RefreshToken.jti == new_payload["jti"]).first()

            assert old_db.revoked is True
            assert new_db.revoked is False
        finally:
            db.close()

    def test_reusing_old_refresh_token_triggers_revocation(self):
        """Security Defense: Reusing an old/revoked refresh token revokes all user tokens."""
        user_id, email, password = _create_test_user("test_refresh_reuse@uzen.uz")

        # Login and rotate token once
        login_res = client.post("/api/auth/login", data={"username": email, "password": password})
        old_cookie = login_res.cookies["refresh_token"]

        client.cookies.set("refresh_token", old_cookie)
        refresh_res = client.post("/api/auth/refresh")
        assert refresh_res.status_code == 200

        # Attempt to reuse old_cookie again!
        client.cookies.set("refresh_token", old_cookie)
        reuse_res = client.post("/api/auth/refresh")
        assert reuse_res.status_code == 401

        # All refresh tokens for this user must now be revoked
        db = SessionLocal()
        try:
            active_tokens = (
                db.query(RefreshToken)
                .filter(RefreshToken.user_id == user_id, RefreshToken.revoked == False)
                .all()
            )
            assert len(active_tokens) == 0
        finally:
            db.close()

    def test_logout_revokes_token_and_clears_cookie(self):
        user_id, email, password = _create_test_user("test_refresh_logout@uzen.uz")

        login_res = client.post("/api/auth/login", data={"username": email, "password": password})
        cookie = login_res.cookies["refresh_token"]

        client.cookies.set("refresh_token", cookie)
        logout_res = client.post("/api/auth/logout")
        assert logout_res.status_code == 204

        # Check DB
        db = SessionLocal()
        try:
            payload = decode_refresh_token(cookie)
            token_db = db.query(RefreshToken).filter(RefreshToken.jti == payload["jti"]).first()
            assert token_db.revoked is True
        finally:
            db.close()

    def test_refresh_without_cookie_returns_401(self):
        client.cookies.clear()
        res = client.post("/api/auth/refresh")
        assert res.status_code == 401

    def test_refresh_with_invalid_jwt_cookie_returns_401(self):
        client.cookies.set("refresh_token", "invalid.token.str")
        res = client.post("/api/auth/refresh")
        assert res.status_code == 401

    def test_refresh_with_token_missing_claims_returns_401(self):
        from jose import jwt
        # Create a refresh token missing 'jti' or 'sub'
        bad_payload = {"type": "refresh", "exp": datetime.utcnow() + timedelta(days=1)}
        bad_token = jwt.encode(bad_payload, settings.REFRESH_SECRET_KEY, algorithm=settings.ALGORITHM)
        client.cookies.set("refresh_token", bad_token)
        res = client.post("/api/auth/refresh")
        assert res.status_code == 401

    def test_refresh_for_deleted_user_returns_401(self):
        user_id, email, password = _create_test_user("test_refresh_deluser@uzen.uz")

        # Login to get valid refresh token in cookie and DB
        login_res = client.post("/api/auth/login", data={"username": email, "password": password})
        cookie = login_res.cookies["refresh_token"]

        # Delete user from DB directly
        db = SessionLocal()
        try:
            db.query(User).filter(User.id == user_id).delete()
            db.commit()
        finally:
            db.close()

        # Attempt to refresh token for deleted user
        client.cookies.set("refresh_token", cookie)
        res = client.post("/api/auth/refresh")
        assert res.status_code == 401



class TestCleanupResilience:
    """Tests to verify cleanup execution and error resilience during login"""

    def test_expired_tokens_are_cleaned_up(self):
        user_id, email, password = _create_test_user("test_refresh_cleanup@uzen.uz")

        # Insert an expired refresh token manually
        db = SessionLocal()
        try:
            expired_token = RefreshToken(
                jti="expired_jti_123",
                user_id=user_id,
                expires_at=datetime.utcnow() - timedelta(days=1),
                revoked=False,
            )
            db.add(expired_token)
            db.commit()
        finally:
            db.close()

        # Login triggers cleanup in background/inline task
        login_res = client.post("/api/auth/login", data={"username": email, "password": password})
        assert login_res.status_code == 200

        # Verify expired token was deleted
        db = SessionLocal()
        try:
            expired_in_db = db.query(RefreshToken).filter(RefreshToken.jti == "expired_jti_123").first()
            assert expired_in_db is None
        finally:
            db.close()

    def test_cleanup_failure_does_not_block_login(self):
        """Simulate a DB cleanup error; login must still succeed smoothly."""
        user_id, email, password = _create_test_user("test_refresh_fail_cleanup@uzen.uz")

        # Test that _cleanup_expired_tokens handles DB exceptions internally without re-raising
        from app.api.auth import _cleanup_expired_tokens
        mock_db = MagicMock()
        mock_db.query.side_effect = Exception("Simulated DB Cleanup Failure")

        # Calling _cleanup_expired_tokens directly with broken DB must NOT raise an exception
        _cleanup_expired_tokens(mock_db)
        mock_db.rollback.assert_called_once()

        # Login endpoint must succeed normally
        res = client.post("/api/auth/login", data={"username": email, "password": password})
        assert res.status_code == 200
        assert "access_token" in res.json()

