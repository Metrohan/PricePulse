"""
Test fixtures.

DB isolation strategy: each test runs inside a transaction that is
rolled back at teardown, so no data persists between tests.
"""
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limit import login_limiter
from app.core.security import hash_password
from app.main import app
from app.models.base import Base
from app.models.channel import Channel
from app.models.enums import UserRole
from app.models.invitation import Invitation
from app.models.user import User

# ---------------------------------------------------------------------------
# Engine — same DB as dev; test isolation via transaction rollback
# ---------------------------------------------------------------------------

_engine = create_engine(settings.database_url, pool_pre_ping=True)


@pytest.fixture(autouse=True)
def _reset_rate_limiter() -> None:
    """Clear the in-process rate limiter before each test to prevent cross-test contamination."""
    login_limiter.reset()


@pytest.fixture(scope="session", autouse=True)
def _ensure_schema() -> None:
    """Create tables if they don't exist (idempotent; alembic is the source of truth)."""
    Base.metadata.create_all(bind=_engine)


# ---------------------------------------------------------------------------
# Per-test DB session with rollback
# ---------------------------------------------------------------------------

@pytest.fixture
def db() -> Session:
    connection = _engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


# ---------------------------------------------------------------------------
# FastAPI test client wired to the isolated session
# ---------------------------------------------------------------------------

@pytest.fixture
def client(db: Session) -> TestClient:
    def _override_get_db():
        yield db

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Common data fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def admin_user(db: Session) -> User:
    user = User(
        email="admin@example.com",
        username="admin",
        password_hash=hash_password("adminpass1"),
        role=UserRole.admin,
    )
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def member_user(db: Session) -> User:
    user = User(
        email="member@example.com",
        username="member",
        password_hash=hash_password("memberpass1"),
        role=UserRole.member,
    )
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def valid_invite(db: Session, admin_user: User) -> Invitation:
    invite = Invitation(
        token=uuid.uuid4(),
        role=UserRole.member,
        created_by=admin_user.id,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db.add(invite)
    db.flush()
    return invite


@pytest.fixture
def channel(db: Session, admin_user: User) -> Channel:
    ch = Channel(
        telegram_channel_id=-1001234567890,
        name="Test İndirim Kanalı",
        username="testchannel",
        added_by=admin_user.id,
    )
    db.add(ch)
    db.flush()
    return ch


@pytest.fixture
def expired_invite(db: Session, admin_user: User) -> Invitation:
    invite = Invitation(
        token=uuid.uuid4(),
        role=UserRole.member,
        created_by=admin_user.id,
        expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
    )
    db.add(invite)
    db.flush()
    return invite
