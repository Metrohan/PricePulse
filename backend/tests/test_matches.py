"""
Tests for GET /matches (ISS-012).
"""
import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.channel import Channel
from app.models.match import Match
from app.models.product import TrackedProduct
from app.models.user import User


def _login(client: TestClient, user: User, password: str) -> None:
    client.post("/auth/login", json={"username": user.username, "password": password})


def _make_product(db: Session, user: User, name: str = "iPhone 15") -> TrackedProduct:
    p = TrackedProduct(id=uuid.uuid4(), user_id=user.id, name=name, is_active=True)
    db.add(p)
    db.flush()
    return p


def _make_match(
    db: Session,
    user: User,
    product: TrackedProduct,
    channel: Channel,
    msg_id: int = 1,
    message_url: str = "https://t.me/c/0/1",
    caption: str | None = None,
) -> Match:
    m = Match(
        id=uuid.uuid4(),
        user_id=user.id,
        product_id=product.id,
        channel_id=channel.id,
        telegram_message_id=msg_id,
        message_url=message_url,
        caption=caption,
        matched_rules={},
    )
    db.add(m)
    db.flush()
    return m


class TestListMatches:
    def test_requires_auth(self, client: TestClient) -> None:
        res = client.get("/matches")
        assert res.status_code == 401

    def test_empty_when_no_matches(
        self, client: TestClient, member_user: User
    ) -> None:
        _login(client, member_user, "memberpass1")
        res = client.get("/matches")
        assert res.status_code == 200
        assert res.json() == []

    def test_returns_own_matches(
        self, client: TestClient, member_user: User, db: Session, channel: Channel
    ) -> None:
        product = _make_product(db, member_user)
        _make_match(db, member_user, product, channel, msg_id=10)

        _login(client, member_user, "memberpass1")
        res = client.get("/matches")
        assert res.status_code == 200
        data = res.json()
        assert len(data) == 1
        assert data[0]["product_name"] == "iPhone 15"
        assert data[0]["channel_name"] == channel.name
        assert data[0]["telegram_message_id"] == 10

    def test_does_not_return_other_users_matches(
        self,
        client: TestClient,
        member_user: User,
        admin_user: User,
        db: Session,
        channel: Channel,
    ) -> None:
        other_product = _make_product(db, admin_user, "Admin's Product")
        _make_match(db, admin_user, other_product, channel, msg_id=20)

        _login(client, member_user, "memberpass1")
        res = client.get("/matches")
        assert res.status_code == 200
        assert res.json() == []

    def test_filter_by_product_id(
        self, client: TestClient, member_user: User, db: Session, channel: Channel
    ) -> None:
        p1 = _make_product(db, member_user, "iPhone 15")
        p2 = _make_product(db, member_user, "Laptop")
        _make_match(db, member_user, p1, channel, msg_id=30)
        _make_match(db, member_user, p2, channel, msg_id=31)

        _login(client, member_user, "memberpass1")
        res = client.get(f"/matches?product_id={p1.id}")
        assert res.status_code == 200
        data = res.json()
        assert len(data) == 1
        assert data[0]["product_name"] == "iPhone 15"

    def test_ordered_newest_first(
        self, client: TestClient, member_user: User, db: Session, channel: Channel
    ) -> None:
        product = _make_product(db, member_user)
        _make_match(db, member_user, product, channel, msg_id=40)
        _make_match(db, member_user, product, channel, msg_id=41)

        _login(client, member_user, "memberpass1")
        res = client.get("/matches")
        assert res.status_code == 200
        data = res.json()
        assert len(data) == 2
        # Newest first — msg_id=41 inserted after msg_id=40
        assert data[0]["telegram_message_id"] == 41
        assert data[1]["telegram_message_id"] == 40

    def test_pagination(
        self, client: TestClient, member_user: User, db: Session, channel: Channel
    ) -> None:
        product = _make_product(db, member_user)
        for i in range(5):
            _make_match(db, member_user, product, channel, msg_id=100 + i)

        _login(client, member_user, "memberpass1")
        page1 = client.get("/matches?per_page=3&page=1").json()
        page2 = client.get("/matches?per_page=3&page=2").json()
        assert len(page1) == 3
        assert len(page2) == 2

    def test_per_page_max_100(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        res = client.get("/matches?per_page=200")
        assert res.status_code == 422

    def test_response_fields(
        self, client: TestClient, member_user: User, db: Session, channel: Channel
    ) -> None:
        product = _make_product(db, member_user, "Test Ürün")
        _make_match(
            db, member_user, product, channel,
            msg_id=50,
            message_url="https://t.me/c/123/50",
            caption="Harika indirim!",
        )

        _login(client, member_user, "memberpass1")
        res = client.get("/matches")
        assert res.status_code == 200
        item = res.json()[0]

        assert item["product_name"] == "Test Ürün"
        assert item["channel_name"] == channel.name
        assert item["telegram_message_id"] == 50
        assert item["message_url"] == "https://t.me/c/123/50"
        assert item["caption"] == "Harika indirim!"
        assert "matched_rules" in item
        assert "created_at" in item
