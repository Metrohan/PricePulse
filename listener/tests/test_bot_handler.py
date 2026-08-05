from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from bot_handler import handle_start


def _event(token: str, chat_id: int = 123):
    return SimpleNamespace(
        pattern_match=SimpleNamespace(group=lambda _index: token),
        chat_id=chat_id,
        respond=AsyncMock(),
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
