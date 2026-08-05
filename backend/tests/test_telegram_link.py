from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.token import TelegramLinkToken
from app.models.user import User


BOT_SECRET = settings.bot_internal_secret
INTERNAL_HEADERS = {"x-internal-secret": BOT_SECRET}


def _login(client: TestClient, user: User, password: str) -> None:
    client.post("/auth/login", json={"username": user.username, "password": password})


def _get_link_token(client: TestClient, member_user: User) -> str:
    _login(client, member_user, "memberpass1")
    return client.post("/me/telegram/link-token").json()["token"]


# ---------------------------------------------------------------------------
# POST /me/telegram/link-token
# ---------------------------------------------------------------------------

class TestCreateLinkToken:
    def test_returns_token_and_deep_link(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        res = client.post("/me/telegram/link-token")
        assert res.status_code == 200
        body = res.json()
        assert "token" in body
        assert "deep_link" in body
        expires_at = datetime.fromisoformat(body["expires_at"])
        remaining = expires_at - datetime.now(timezone.utc)
        assert timedelta(minutes=9, seconds=50) <= remaining <= timedelta(minutes=10)

    def test_deep_link_contains_token(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        body = client.post("/me/telegram/link-token").json()
        assert body["token"] in body["deep_link"]

    def test_unauthenticated_rejected(self, client: TestClient) -> None:
        res = client.post("/me/telegram/link-token")
        assert res.status_code == 401

    def test_second_request_invalidates_first_token(
        self, client: TestClient, member_user: User, db: Session
    ) -> None:
        _login(client, member_user, "memberpass1")
        first_token = client.post("/me/telegram/link-token").json()["token"]
        client.post("/me/telegram/link-token")  # second request
        # First token should no longer exist (deleted)
        old = db.query(TelegramLinkToken).filter(TelegramLinkToken.token == first_token).first()
        assert old is None


# ---------------------------------------------------------------------------
# POST /internal/telegram/verify-link
# ---------------------------------------------------------------------------

class TestVerifyLink:
    def test_valid_token_links_chat_id(
        self, client: TestClient, member_user: User, db: Session
    ) -> None:
        token = _get_link_token(client, member_user)
        res = client.post(
            "/internal/telegram/verify-link",
            json={"token": token, "chat_id": 123456789},
            headers=INTERNAL_HEADERS,
        )
        assert res.status_code == 200
        db.refresh(member_user)
        assert member_user.telegram_chat_id == 123456789

    def test_token_marked_used(
        self, client: TestClient, member_user: User, db: Session
    ) -> None:
        token = _get_link_token(client, member_user)
        client.post(
            "/internal/telegram/verify-link",
            json={"token": token, "chat_id": 111},
            headers=INTERNAL_HEADERS,
        )
        link_token = db.query(TelegramLinkToken).filter(TelegramLinkToken.token == token).first()
        assert link_token is not None
        assert link_token.used_at is not None

    def test_used_token_rejected(
        self, client: TestClient, member_user: User, db: Session
    ) -> None:
        token = _get_link_token(client, member_user)
        client.post(
            "/internal/telegram/verify-link",
            json={"token": token, "chat_id": 111},
            headers=INTERNAL_HEADERS,
        )
        # Second use of the same token
        res = client.post(
            "/internal/telegram/verify-link",
            json={"token": token, "chat_id": 222},
            headers=INTERNAL_HEADERS,
        )
        assert res.status_code == 400

    def test_expired_token_rejected(
        self, client: TestClient, member_user: User, db: Session
    ) -> None:
        expired = TelegramLinkToken(
            user_id=member_user.id,
            token="expired-token-uuid",
            expires_at=datetime.now(timezone.utc) - timedelta(minutes=1),
        )
        db.add(expired)
        db.flush()
        res = client.post(
            "/internal/telegram/verify-link",
            json={"token": "expired-token-uuid", "chat_id": 999},
            headers=INTERNAL_HEADERS,
        )
        assert res.status_code == 400
        db.refresh(member_user)
        assert member_user.telegram_chat_id is None

    def test_wrong_secret_rejected(
        self, client: TestClient, member_user: User
    ) -> None:
        token = _get_link_token(client, member_user)
        res = client.post(
            "/internal/telegram/verify-link",
            json={"token": token, "chat_id": 123},
            headers={"x-internal-secret": "wrong"},
        )
        assert res.status_code == 403

    def test_missing_secret_rejected(
        self, client: TestClient, member_user: User
    ) -> None:
        token = _get_link_token(client, member_user)
        res = client.post(
            "/internal/telegram/verify-link",
            json={"token": token, "chat_id": 123},
        )
        assert res.status_code == 422  # Header required

    def test_nonexistent_token_rejected(self, client: TestClient) -> None:
        res = client.post(
            "/internal/telegram/verify-link",
            json={"token": "does-not-exist", "chat_id": 123},
            headers=INTERNAL_HEADERS,
        )
        assert res.status_code == 400


# ---------------------------------------------------------------------------
# DELETE /me/telegram
# ---------------------------------------------------------------------------

class TestUnlinkTelegram:
    def test_unlink_clears_chat_id(
        self, client: TestClient, member_user: User, db: Session
    ) -> None:
        # Set chat_id directly
        member_user.telegram_chat_id = 999999
        db.flush()

        _login(client, member_user, "memberpass1")
        res = client.delete("/me/telegram")
        assert res.status_code == 204
        db.refresh(member_user)
        assert member_user.telegram_chat_id is None

    def test_unlink_idempotent_when_not_linked(
        self, client: TestClient, member_user: User
    ) -> None:
        _login(client, member_user, "memberpass1")
        res = client.delete("/me/telegram")
        assert res.status_code == 204

    def test_unauthenticated_rejected(self, client: TestClient) -> None:
        res = client.delete("/me/telegram")
        assert res.status_code == 401
