"""Idempotent fixed-user provisioning for the self-hosted deployment."""
import os
from dataclasses import dataclass

from sqlalchemy import or_
from sqlalchemy.orm import Session

from .core.database import SessionLocal
from .core.security import hash_password
from .models.enums import UserRole
from .models.user import User


@dataclass(frozen=True)
class SeedUser:
    email: str
    username: str
    password: str
    role: UserRole


def seed_users(db: Session, users: list[SeedUser]) -> int:
    """Create missing users, rejecting ambiguous email/username collisions."""
    created = 0
    for candidate in users:
        existing = (
            db.query(User)
            .filter(
                or_(
                    User.email == candidate.email,
                    User.username == candidate.username,
                )
            )
            .first()
        )
        if existing:
            if (
                existing.email != candidate.email
                or existing.username != candidate.username
            ):
                raise ValueError(
                    f"Seed identity collision for {candidate.email}/{candidate.username}"
                )
            if existing.role != candidate.role or not existing.is_active:
                raise ValueError(
                    "Seed role or active-state drift for "
                    f"{candidate.email}/{candidate.username}"
                )
            continue
        db.add(
            User(
                email=candidate.email,
                username=candidate.username,
                password_hash=hash_password(candidate.password),
                role=candidate.role,
            )
        )
        created += 1
    db.commit()
    return created


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"{name} is required for user provisioning")
    return value


def configured_users() -> list[SeedUser]:
    return [
        SeedUser(
            email=_required("SEED_ADMIN_EMAIL"),
            username=_required("SEED_ADMIN_USERNAME"),
            password=_required("SEED_ADMIN_PASSWORD"),
            role=UserRole.admin,
        ),
        SeedUser(
            email=_required("SEED_MEMBER_EMAIL"),
            username=_required("SEED_MEMBER_USERNAME"),
            password=_required("SEED_MEMBER_PASSWORD"),
            role=UserRole.member,
        ),
    ]


def main() -> None:
    with SessionLocal() as db:
        created = seed_users(db, configured_users())
    print(f"Provisioning complete: {created} user(s) created")


if __name__ == "__main__":
    main()
