import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, generate_refresh_token, hash_token
from app.models.enums import UserRole
from app.models.invitation import Invitation
from app.models.token import RefreshToken
from app.models.user import User


# ---------------------------------------------------------------------------
# Register
# ---------------------------------------------------------------------------

class TestRegister:
    def test_success(self, client: TestClient, valid_invite: Invitation) -> None:
        res = client.post("/auth/register", json={
            "invite_token": str(valid_invite.token),
            "email": "new@example.com",
            "username": "newuser",
            "password": "securepass1",
        })
        assert res.status_code == 201
        body = res.json()
        assert body["email"] == "new@example.com"
        assert body["username"] == "newuser"
        assert body["role"] == "member"

    def test_invite_marked_used(self, client: TestClient, valid_invite: Invitation, db: Session) -> None:
        client.post("/auth/register", json={
            "invite_token": str(valid_invite.token),
            "email": "new2@example.com",
            "username": "newuser2",
            "password": "securepass1",
        })
        db.refresh(valid_invite)
        assert valid_invite.used_at is not None

    def test_expired_token(self, client: TestClient, expired_invite: Invitation) -> None:
        res = client.post("/auth/register", json={
            "invite_token": str(expired_invite.token),
            "email": "x@example.com",
            "username": "xuser",
            "password": "securepass1",
        })
        assert res.status_code == 400

    def test_invalid_token_format(self, client: TestClient) -> None:
        res = client.post("/auth/register", json={
            "invite_token": "not-a-uuid",
            "email": "x@example.com",
            "username": "xuser",
            "password": "securepass1",
        })
        assert res.status_code == 400

    def test_used_token_rejected(self, client: TestClient, valid_invite: Invitation) -> None:
        payload = {
            "invite_token": str(valid_invite.token),
            "email": "first@example.com",
            "username": "firstuser",
            "password": "securepass1",
        }
        assert client.post("/auth/register", json=payload).status_code == 201
        # Second registration with same token
        payload["email"] = "second@example.com"
        payload["username"] = "seconduser"
        res = client.post("/auth/register", json=payload)
        assert res.status_code == 400

    def test_duplicate_email(self, client: TestClient, valid_invite: Invitation, member_user: User) -> None:
        res = client.post("/auth/register", json={
            "invite_token": str(valid_invite.token),
            "email": member_user.email,
            "username": "uniqueuser",
            "password": "securepass1",
        })
        assert res.status_code == 409

    def test_duplicate_username(self, client: TestClient, valid_invite: Invitation, member_user: User) -> None:
        res = client.post("/auth/register", json={
            "invite_token": str(valid_invite.token),
            "email": "unique@example.com",
            "username": member_user.username,
            "password": "securepass1",
        })
        assert res.status_code == 409

    def test_short_password_rejected(self, client: TestClient, valid_invite: Invitation) -> None:
        res = client.post("/auth/register", json={
            "invite_token": str(valid_invite.token),
            "email": "x@example.com",
            "username": "xuser",
            "password": "short",
        })
        assert res.status_code == 422


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------

class TestLogin:
    def test_login_with_username(self, client: TestClient, member_user: User) -> None:
        res = client.post("/auth/login", json={
            "username": member_user.username,
            "password": "memberpass1",
        })
        assert res.status_code == 200
        assert "access_token" in res.cookies
        assert "refresh_token" in res.cookies

    def test_login_with_email(self, client: TestClient, member_user: User) -> None:
        res = client.post("/auth/login", json={
            "username": member_user.email,
            "password": "memberpass1",
        })
        assert res.status_code == 200

    def test_wrong_password(self, client: TestClient, member_user: User) -> None:
        res = client.post("/auth/login", json={
            "username": member_user.username,
            "password": "wrongpassword",
        })
        assert res.status_code == 401

    def test_unknown_user(self, client: TestClient) -> None:
        res = client.post("/auth/login", json={
            "username": "nobody",
            "password": "anything",
        })
        assert res.status_code == 401

    def test_inactive_user_rejected(self, client: TestClient, member_user: User, db: Session) -> None:
        member_user.is_active = False
        db.flush()
        res = client.post("/auth/login", json={
            "username": member_user.username,
            "password": "memberpass1",
        })
        assert res.status_code == 403

    def test_rate_limit(self, client: TestClient, member_user: User) -> None:
        for _ in range(10):
            client.post("/auth/login", json={"username": member_user.username, "password": "wrong"})
        res = client.post("/auth/login", json={"username": member_user.username, "password": "wrong"})
        assert res.status_code == 429

    def test_rate_limit_does_not_share_bucket_between_accounts(
        self, client: TestClient, member_user: User, admin_user: User
    ) -> None:
        for _ in range(10):
            client.post(
                "/auth/login",
                json={"username": member_user.username, "password": "wrong"},
            )

        res = client.post(
            "/auth/login",
            json={"username": admin_user.username, "password": "adminpass1"},
        )

        assert res.status_code == 200


# ---------------------------------------------------------------------------
# Me
# ---------------------------------------------------------------------------

class TestMe:
    def test_unauthorized(self, client: TestClient) -> None:
        res = client.get("/auth/me")
        assert res.status_code == 401

    def test_authorized(self, client: TestClient, member_user: User) -> None:
        # Login first to get cookie
        client.post("/auth/login", json={"username": member_user.username, "password": "memberpass1"})
        res = client.get("/auth/me")
        assert res.status_code == 200
        assert res.json()["username"] == member_user.username

    def test_inactive_user_rejected(self, client: TestClient, member_user: User, db: Session) -> None:
        client.post("/auth/login", json={"username": member_user.username, "password": "memberpass1"})
        # Deactivate after login (token still valid but user inactive)
        member_user.is_active = False
        db.flush()
        res = client.get("/auth/me")
        assert res.status_code == 401


# ---------------------------------------------------------------------------
# Refresh
# ---------------------------------------------------------------------------

class TestRefresh:
    def test_refresh_issues_new_access_token(self, client: TestClient, member_user: User) -> None:
        client.post("/auth/login", json={"username": member_user.username, "password": "memberpass1"})
        old_access = client.cookies.get("access_token")
        res = client.post("/auth/refresh")
        assert res.status_code == 200
        new_access = client.cookies.get("access_token")
        assert new_access != old_access  # New token issued

    def test_no_refresh_token(self, client: TestClient) -> None:
        res = client.post("/auth/refresh")
        assert res.status_code == 401

    def test_revoked_refresh_token(self, client: TestClient, member_user: User, db: Session) -> None:
        client.post("/auth/login", json={"username": member_user.username, "password": "memberpass1"})
        raw_refresh = client.cookies.get("refresh_token")
        # Revoke the token directly in DB
        db_token = db.query(RefreshToken).filter(
            RefreshToken.token_hash == hash_token(raw_refresh)
        ).first()
        assert db_token is not None
        db_token.revoked_at = datetime.now(timezone.utc)
        db.flush()
        res = client.post("/auth/refresh")
        assert res.status_code == 401


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------

class TestLogout:
    def test_logout_clears_cookies(self, client: TestClient, member_user: User) -> None:
        client.post("/auth/login", json={"username": member_user.username, "password": "memberpass1"})
        res = client.post("/auth/logout")
        assert res.status_code == 200
        # After logout, /me should be 401
        assert client.get("/auth/me").status_code == 401

    def test_logout_revokes_refresh_token(self, client: TestClient, member_user: User, db: Session) -> None:
        client.post("/auth/login", json={"username": member_user.username, "password": "memberpass1"})
        raw_refresh = client.cookies.get("refresh_token")
        client.post("/auth/logout")
        db_token = db.query(RefreshToken).filter(
            RefreshToken.token_hash == hash_token(raw_refresh)
        ).first()
        assert db_token is not None
        assert db_token.revoked_at is not None


class TestProductionCookies:
    def test_login_and_refresh_set_secure_cookie_in_production(
        self, client: TestClient, member_user: User, monkeypatch
    ) -> None:
        from app.api import auth as auth_module

        monkeypatch.setattr(auth_module.settings, "app_env", "production")
        login_res = client.post(
            "/auth/login",
            json={"username": member_user.username, "password": "memberpass1"},
        )
        assert login_res.status_code == 200
        set_cookies = login_res.headers.get_list("set-cookie")
        assert len(set_cookies) == 2
        assert all("; Secure" in c for c in set_cookies)

        refresh_res = client.post(
            "/auth/refresh",
            cookies={"refresh_token": login_res.cookies["refresh_token"]},
        )
        assert refresh_res.status_code == 200
        refresh_cookies = refresh_res.headers.get_list("set-cookie")
        assert len(refresh_cookies) == 1
        assert "; Secure" in refresh_cookies[0]

    def test_login_omits_secure_cookie_in_development(
        self, client: TestClient, member_user: User, monkeypatch
    ) -> None:
        from app.api import auth as auth_module

        monkeypatch.setattr(auth_module.settings, "app_env", "development")
        login_res = client.post(
            "/auth/login",
            json={"username": member_user.username, "password": "memberpass1"},
        )
        assert login_res.status_code == 200
        set_cookies = login_res.headers.get_list("set-cookie")
        assert all("; Secure" not in c for c in set_cookies)

