import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.channel import Channel
from app.models.user import User


CHANNEL_PAYLOAD = {
    "telegram_channel_id": -1001234567890,
    "name": "Test İndirim Kanalı",
    "username": "testchannel",
}


class TestChannelCreate:
    def test_admin_can_create(self, client: TestClient, admin_user: User) -> None:
        client.post("/auth/login", json={"username": admin_user.username, "password": "adminpass1"})
        res = client.post("/admin/channels", json=CHANNEL_PAYLOAD)
        assert res.status_code == 201
        body = res.json()
        assert body["telegram_channel_id"] == CHANNEL_PAYLOAD["telegram_channel_id"]
        assert body["name"] == CHANNEL_PAYLOAD["name"]
        assert body["username"] == CHANNEL_PAYLOAD["username"]
        assert body["is_active"] is True

    def test_member_cannot_create(self, client: TestClient, member_user: User) -> None:
        client.post("/auth/login", json={"username": member_user.username, "password": "memberpass1"})
        res = client.post("/admin/channels", json=CHANNEL_PAYLOAD)
        assert res.status_code == 403

    def test_unauthenticated_cannot_create(self, client: TestClient) -> None:
        res = client.post("/admin/channels", json=CHANNEL_PAYLOAD)
        assert res.status_code == 401

    def test_duplicate_channel_id_rejected(self, client: TestClient, admin_user: User) -> None:
        client.post("/auth/login", json={"username": admin_user.username, "password": "adminpass1"})
        client.post("/admin/channels", json=CHANNEL_PAYLOAD)
        res = client.post("/admin/channels", json=CHANNEL_PAYLOAD)
        assert res.status_code == 409

    def test_without_username(self, client: TestClient, admin_user: User) -> None:
        client.post("/auth/login", json={"username": admin_user.username, "password": "adminpass1"})
        payload = {"telegram_channel_id": -9999, "name": "No Username"}
        res = client.post("/admin/channels", json=payload)
        assert res.status_code == 201
        assert res.json()["username"] is None


class TestChannelList:
    def test_admin_can_list(self, client: TestClient, admin_user: User, channel: Channel) -> None:
        client.post("/auth/login", json={"username": admin_user.username, "password": "adminpass1"})
        res = client.get("/admin/channels")
        assert res.status_code == 200
        ids = [c["telegram_channel_id"] for c in res.json()]
        assert channel.telegram_channel_id in ids

    def test_member_cannot_list(self, client: TestClient, member_user: User) -> None:
        client.post("/auth/login", json={"username": member_user.username, "password": "memberpass1"})
        res = client.get("/admin/channels")
        assert res.status_code == 403

    def test_empty_list(self, client: TestClient, admin_user: User) -> None:
        client.post("/auth/login", json={"username": admin_user.username, "password": "adminpass1"})
        res = client.get("/admin/channels")
        assert res.status_code == 200
        assert res.json() == []


class TestChannelUpdate:
    def test_update_name(self, client: TestClient, admin_user: User, channel: Channel) -> None:
        client.post("/auth/login", json={"username": admin_user.username, "password": "adminpass1"})
        res = client.patch(f"/admin/channels/{channel.id}", json={"name": "Yeni İsim"})
        assert res.status_code == 200
        assert res.json()["name"] == "Yeni İsim"

    def test_deactivate_channel(self, client: TestClient, admin_user: User, channel: Channel) -> None:
        client.post("/auth/login", json={"username": admin_user.username, "password": "adminpass1"})
        res = client.patch(f"/admin/channels/{channel.id}", json={"is_active": False})
        assert res.status_code == 200
        assert res.json()["is_active"] is False

    def test_update_nonexistent(self, client: TestClient, admin_user: User) -> None:
        import uuid
        client.post("/auth/login", json={"username": admin_user.username, "password": "adminpass1"})
        res = client.patch(f"/admin/channels/{uuid.uuid4()}", json={"name": "X"})
        assert res.status_code == 404


class TestChannelDelete:
    def test_admin_can_delete(self, client: TestClient, admin_user: User, channel: Channel, db: Session) -> None:
        client.post("/auth/login", json={"username": admin_user.username, "password": "adminpass1"})
        res = client.delete(f"/admin/channels/{channel.id}")
        assert res.status_code == 204
        assert db.get(Channel, channel.id) is None

    def test_delete_nonexistent(self, client: TestClient, admin_user: User) -> None:
        import uuid
        client.post("/auth/login", json={"username": admin_user.username, "password": "adminpass1"})
        res = client.delete(f"/admin/channels/{uuid.uuid4()}")
        assert res.status_code == 404

    def test_member_cannot_delete(self, client: TestClient, member_user: User, channel: Channel) -> None:
        client.post("/auth/login", json={"username": member_user.username, "password": "memberpass1"})
        res = client.delete(f"/admin/channels/{channel.id}")
        assert res.status_code == 403
