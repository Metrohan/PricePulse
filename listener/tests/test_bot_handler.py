from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from sqlalchemy.orm import Session

from bot_handler import (
    handle_add_command,
    handle_list_command,
    handle_pause_callback,
    handle_pause_command,
    handle_start,
)
from models import MatchRule, TrackedProduct


class _NoCloseSessionProxy:
    def __init__(self, db: Session) -> None:
        self._db = db

    def __getattr__(self, name: str):
        return getattr(self._db, name)

    def commit(self) -> None:
        self._db.flush()

    def close(self) -> None:
        pass


def _event(token: str, chat_id: int = 123):
    return SimpleNamespace(
        pattern_match=SimpleNamespace(group=lambda _index: token),
        chat_id=chat_id,
        respond=AsyncMock(),
        answer=AsyncMock(),
    )


@pytest.mark.asyncio
async def test_start_without_token_explains_linking() -> None:
    event = _event("")
    post = AsyncMock()

    await handle_start(event, "http://api:8000", "secret", post=post)

    post.assert_not_awaited()
    assert "web panelinden" in event.respond.await_args.args[0]


@pytest.mark.asyncio
async def test_start_verifies_token_and_confirms_link() -> None:
    event = _event("token-1", chat_id=456)
    response = SimpleNamespace(status_code=200, json=lambda: {"username": "meto"})
    post = AsyncMock(return_value=response)

    await handle_start(event, "http://api:8000", "secret", post=post)

    post.assert_awaited_once_with(
        "http://api:8000/internal/telegram/verify-link",
        json={"token": "token-1", "chat_id": 456},
        headers={"x-internal-secret": "secret"},
    )
    assert "başarıyla bağlandı" in event.respond.await_args.args[0]


@pytest.mark.asyncio
async def test_bot_add_list_and_pause_flow(db: Session, test_user) -> None:
    test_user.telegram_chat_id = 777001
    db.flush()
    factory = lambda: _NoCloseSessionProxy(db)  # noqa: E731

    add_ev = _event("RTX 4060", chat_id=777001)
    await handle_add_command(add_ev, factory)
    assert "Takibe alındı: RTX 4060" in add_ev.respond.await_args.args[0]

    product = db.query(TrackedProduct).filter_by(user_id=test_user.id, name="RTX 4060").one()
    rule = db.query(MatchRule).filter_by(product_id=product.id).one()
    assert rule.value == "rtx 4060"

    list_ev = _event("", chat_id=777001)
    await handle_list_command(list_ev, factory)
    assert "1. RTX 4060" in list_ev.respond.await_args.args[0]

    pause_ev = _event("1", chat_id=777001)
    await handle_pause_command(pause_ev, factory)
    assert "Takip duraklatıldı: RTX 4060" in pause_ev.respond.await_args.args[0]
    db.refresh(product)
    assert product.is_active is False


@pytest.mark.asyncio
async def test_pause_callback_pauses_own_product(db: Session, test_user) -> None:
    test_user.telegram_chat_id = 777002
    db.flush()
    factory = lambda: _NoCloseSessionProxy(db)  # noqa: E731

    add_ev = _event("SSD 1TB", chat_id=777002)
    await handle_add_command(add_ev, factory)
    product = db.query(TrackedProduct).filter_by(user_id=test_user.id, name="SSD 1TB").one()

    cb_ev = SimpleNamespace(
        pattern_match=SimpleNamespace(group=lambda _i: str(product.id).encode()),
        chat_id=777002,
        respond=AsyncMock(),
        answer=AsyncMock(),
    )
    await handle_pause_callback(cb_ev, factory)
    db.refresh(product)
    assert product.is_active is False
    cb_ev.answer.assert_awaited_once()

