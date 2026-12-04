from fastapi.testclient import TestClient

from app.models.user import User


def _login(client: TestClient, username: str, password: str) -> None:
    res = client.post("/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200


class TestChangePassword:
    def test_change_password_updates_credentials(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user.username, "memberpass1")

        bad = client.post(
            "/auth/change-password",
            json={"current_password": "wrongpassword", "new_password": "newpassword123"},
        )
        assert bad.status_code == 400

        ok = client.post(
            "/auth/change-password",
            json={"current_password": "memberpass1", "new_password": "newpassword123"},
        )
        assert ok.status_code == 200

        client.post("/auth/logout")
        old_login = client.post(
            "/auth/login", json={"username": member_user.username, "password": "memberpass1"}
        )
        assert old_login.status_code == 401

        new_login = client.post(
            "/auth/login", json={"username": member_user.username, "password": "newpassword123"}
        )
        assert new_login.status_code == 200


class TestAdminInvitations:
    def test_admin_can_create_and_list_invitations(
        self, client: TestClient, admin_user: User
    ) -> None:
        _login(client, admin_user.username, "adminpass1")
        res = client.post("/admin/invitations", json={"role": "member", "expires_in_hours": 48})
        assert res.status_code == 201
        created = res.json()
        assert created["role"] == "member"
        assert created["token"]

        listing = client.get("/admin/invitations")
        assert listing.status_code == 200
        tokens = [row["token"] for row in listing.json()]
        assert created["token"] in tokens

    def test_member_cannot_create_invitation(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user.username, "memberpass1")
        res = client.post("/admin/invitations", json={"role": "member"})
        assert res.status_code == 403


class TestProductTestMatch:
    def test_test_match_evaluates_include_required_and_exclude(
        self, client: TestClient, member_user: User
    ) -> None:
        _login(client, member_user.username, "memberpass1")
        product = client.post("/products", json={"name": "Ekran Kartı"}).json()
        pid = product["id"]

        client.post(f"/products/{pid}/rules", json={"rule_type": "include", "value": "rtx 4060"})
        client.post(f"/products/{pid}/rules", json={"rule_type": "exclude", "value": "laptop"})

        hit = client.post(
            f"/products/{pid}/test-match",
            json={"text": "ASUS RTX 4060 8GB Ekran Kartı 11.999 TL"},
        )
        assert hit.status_code == 200
        assert hit.json()["matched"] is True

        vetoed = client.post(
            f"/products/{pid}/test-match",
            json={"text": "RTX 4060 Laptop 29.999 TL"},
        )
        assert vetoed.status_code == 200
        assert vetoed.json()["matched"] is False
        assert "laptop" in vetoed.json()["matched_exclude"]
