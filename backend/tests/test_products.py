import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.product import MatchRule, TrackedProduct
from app.models.user import User


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _login(client: TestClient, user: User, password: str) -> None:
    client.post("/auth/login", json={"username": user.username, "password": password})


def _create_product(client: TestClient, name: str = "iPhone 15") -> dict:
    return client.post("/products", json={"name": name}).json()


# ---------------------------------------------------------------------------
# Product CRUD
# ---------------------------------------------------------------------------

class TestProductCreate:
    def test_member_can_create(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        res = client.post("/products", json={"name": "iPhone 15"})
        assert res.status_code == 201
        body = res.json()
        assert body["name"] == "iPhone 15"
        assert body["is_active"] is True

    def test_unauthenticated_rejected(self, client: TestClient) -> None:
        res = client.post("/products", json={"name": "Test"})
        assert res.status_code == 401

    def test_empty_name_rejected(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        res = client.post("/products", json={"name": ""})
        assert res.status_code == 422


class TestProductList:
    def test_lists_own_products(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        _create_product(client, "Product A")
        _create_product(client, "Product B")
        res = client.get("/products")
        assert res.status_code == 200
        names = [p["name"] for p in res.json()]
        assert "Product A" in names
        assert "Product B" in names

    def test_does_not_show_other_users_products(
        self, client: TestClient, member_user: User, admin_user: User, db: Session
    ) -> None:
        # admin creates a product directly in DB
        other_product = TrackedProduct(name="Admin Product", user_id=admin_user.id)
        db.add(other_product)
        db.flush()

        _login(client, member_user, "memberpass1")
        res = client.get("/products")
        names = [p["name"] for p in res.json()]
        assert "Admin Product" not in names

    def test_inactive_products_not_listed(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        product = _create_product(client, "Hidden Product")
        client.delete(f"/products/{product['id']}")
        res = client.get("/products")
        names = [p["name"] for p in res.json()]
        assert "Hidden Product" not in names


class TestProductDetail:
    def test_get_own_product(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        product = _create_product(client)
        res = client.get(f"/products/{product['id']}")
        assert res.status_code == 200
        assert res.json()["id"] == product["id"]
        assert "rules" in res.json()

    def test_other_user_product_not_found(
        self, client: TestClient, member_user: User, admin_user: User, db: Session
    ) -> None:
        other_product = TrackedProduct(name="Admin Product", user_id=admin_user.id)
        db.add(other_product)
        db.flush()

        _login(client, member_user, "memberpass1")
        res = client.get(f"/products/{other_product.id}")
        assert res.status_code == 404

    def test_nonexistent_product(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        res = client.get(f"/products/{uuid.uuid4()}")
        assert res.status_code == 404


class TestProductUpdate:
    def test_rename_product(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        product = _create_product(client, "Old Name")
        res = client.patch(f"/products/{product['id']}", json={"name": "New Name"})
        assert res.status_code == 200
        assert res.json()["name"] == "New Name"

    def test_deactivate_product(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        product = _create_product(client)
        res = client.patch(f"/products/{product['id']}", json={"is_active": False})
        assert res.status_code == 200
        assert res.json()["is_active"] is False


class TestProductDelete:
    def test_soft_delete(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        product = _create_product(client)
        res = client.delete(f"/products/{product['id']}")
        assert res.status_code == 204
        # Should not appear in list
        names = [p["name"] for p in client.get("/products").json()]
        assert product["name"] not in names

    def test_delete_other_user_product(
        self, client: TestClient, member_user: User, admin_user: User, db: Session
    ) -> None:
        other = TrackedProduct(name="Admin Product", user_id=admin_user.id)
        db.add(other)
        db.flush()
        _login(client, member_user, "memberpass1")
        res = client.delete(f"/products/{other.id}")
        assert res.status_code == 404


# ---------------------------------------------------------------------------
# Rule management
# ---------------------------------------------------------------------------

class TestRuleAdd:
    def test_add_include_rule(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        product = _create_product(client)
        res = client.post(
            f"/products/{product['id']}/rules",
            json={"rule_type": "include", "value": "iPhone 15"},
        )
        assert res.status_code == 201
        body = res.json()
        assert body["rule_type"] == "include"
        # Value must be normalized
        assert body["value"] == "iphone 15"

    def test_turkish_normalization_in_rule(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        product = _create_product(client)
        res = client.post(
            f"/products/{product['id']}/rules",
            json={"rule_type": "include", "value": "İNDİRİM"},
        )
        assert res.status_code == 201
        assert res.json()["value"] == "indirim"

    def test_rule_on_other_user_product(
        self, client: TestClient, member_user: User, admin_user: User, db: Session
    ) -> None:
        other = TrackedProduct(name="Admin Product", user_id=admin_user.id)
        db.add(other)
        db.flush()
        _login(client, member_user, "memberpass1")
        res = client.post(
            f"/products/{other.id}/rules",
            json={"rule_type": "include", "value": "test"},
        )
        assert res.status_code == 404

    def test_value_too_long_rejected(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        product = _create_product(client)
        res = client.post(
            f"/products/{product['id']}/rules",
            json={"rule_type": "include", "value": "x" * 201},
        )
        assert res.status_code == 422

    @pytest.mark.parametrize("value", ["!!!", "   ", "…—"])
    def test_value_empty_after_normalization_rejected(
        self, client: TestClient, member_user: User, value: str
    ) -> None:
        _login(client, member_user, "memberpass1")
        product = _create_product(client)

        res = client.post(
            f"/products/{product['id']}/rules",
            json={"rule_type": "include", "value": value},
        )

        assert res.status_code == 422

    def test_all_rule_types(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        product = _create_product(client)
        for rule_type in ("include", "required", "exclude"):
            res = client.post(
                f"/products/{product['id']}/rules",
                json={"rule_type": rule_type, "value": rule_type},
            )
            assert res.status_code == 201

    def test_rules_appear_in_product_detail(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        product = _create_product(client)
        client.post(
            f"/products/{product['id']}/rules",
            json={"rule_type": "include", "value": "test keyword"},
        )
        detail = client.get(f"/products/{product['id']}").json()
        assert len(detail["rules"]) == 1
        assert detail["rules"][0]["value"] == "test keyword"


class TestRuleDelete:
    def test_delete_rule(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        product = _create_product(client)
        rule = client.post(
            f"/products/{product['id']}/rules",
            json={"rule_type": "include", "value": "test"},
        ).json()
        res = client.delete(f"/products/{product['id']}/rules/{rule['id']}")
        assert res.status_code == 204
        detail = client.get(f"/products/{product['id']}").json()
        assert len(detail["rules"]) == 0

    def test_delete_nonexistent_rule(self, client: TestClient, member_user: User) -> None:
        _login(client, member_user, "memberpass1")
        product = _create_product(client)
        res = client.delete(f"/products/{product['id']}/rules/{uuid.uuid4()}")
        assert res.status_code == 404
