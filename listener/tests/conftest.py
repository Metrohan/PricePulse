"""
Listener test fixtures.

Uses the same PostgreSQL instance as the backend tests.
Each test rolls back via transaction savepoint.
"""
import os
import sys

# Make listener modules importable (they live in /app, not a package)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from config import load_config
from models import Base, Channel, User, UserRole

_config = load_config()
_engine = create_engine(_config.database_url, pool_pre_ping=True)

_DUMMY_USER_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")


@pytest.fixture(scope="session", autouse=True)
def _ensure_schema() -> None:
    """Tables are created by Alembic migrations; this is a no-op safety check."""
    pass  # Alembic already applied migrations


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


@pytest.fixture
def test_user(db: Session) -> User:
    """Minimal user row satisfying the FK constraint on channels.added_by."""
    user = User(
        id=_DUMMY_USER_ID,
        email="testadmin@example.com",
        username="testadmin",
        password_hash="$2b$12$placeholder",
        role=UserRole.admin,
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def active_channel(db: Session, test_user: User) -> Channel:
    """A real channel row visible within the test transaction."""
    ch = Channel(
        id=uuid.uuid4(),
        telegram_channel_id=-1001111111111,
        name="Test Kanal",
        is_active=True,
        added_by=test_user.id,
    )
    db.add(ch)
    db.flush()
    return ch


@pytest.fixture
def inactive_channel(db: Session, test_user: User) -> Channel:
    ch = Channel(
        id=uuid.uuid4(),
        telegram_channel_id=-1009999999999,
        name="Pasif Kanal",
        is_active=False,
        added_by=test_user.id,
    )
    db.add(ch)
    db.flush()
    return ch
