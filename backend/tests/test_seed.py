import pytest
from sqlalchemy.orm import Session

from app.models.enums import UserRole
from app.models.user import User
from app.seed import SeedUser, seed_users


def test_seed_users_is_idempotent(db: Session) -> None:
    users = [
        SeedUser(
            email="owner@example.com",
            username="owner",
            password="strong-password-1",
            role=UserRole.admin,
        ),
        SeedUser(
            email="member-seed@example.com",
            username="member-seed",
            password="strong-password-2",
            role=UserRole.member,
        ),
    ]

    assert seed_users(db, users) == 2
    assert seed_users(db, users) == 0
    assert db.query(User).filter(User.email.in_([u.email for u in users])).count() == 2


def test_seed_users_rejects_identity_collision(db: Session) -> None:
    first = SeedUser(
        email="same@example.com",
        username="first",
        password="strong-password-1",
        role=UserRole.admin,
    )
    conflicting = SeedUser(
        email="same@example.com",
        username="different",
        password="strong-password-2",
        role=UserRole.admin,
    )

    seed_users(db, [first])

    try:
        seed_users(db, [conflicting])
    except ValueError as exc:
        assert "collision" in str(exc).lower()
    else:
        raise AssertionError("Expected identity collision")


@pytest.mark.parametrize(
    ("role", "is_active"),
    [(UserRole.member, True), (UserRole.admin, False)],
)
def test_seed_users_rejects_role_or_state_drift(
    db: Session, role: UserRole, is_active: bool
) -> None:
    existing = User(
        email="configured-admin@example.com",
        username="configured-admin",
        password_hash="existing-hash",
        role=role,
        is_active=is_active,
    )
    db.add(existing)
    db.flush()
    configured = SeedUser(
        email=existing.email,
        username=existing.username,
        password="strong-password-1",
        role=UserRole.admin,
    )

    with pytest.raises(ValueError, match="role or active-state drift"):
        seed_users(db, [configured])
