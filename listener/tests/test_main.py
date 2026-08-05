import asyncio
import signal
import subprocess
import sys
import uuid
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from telethon.errors import FloodWaitError

import main as listener_main


@contextmanager
def _session_context(session: object):
    yield session


def test_real_sigterm_sets_shutdown_event() -> None:
    code = """
import asyncio
import signal
import main

signal.signal(signal.SIGTERM, main._handle_signal)
print('ready', flush=True)

async def run():
    await asyncio.wait_for(main._shutdown.wait(), timeout=3)
    print('shutdown-set', flush=True)

asyncio.run(run())
"""
    process = subprocess.Popen(
        [sys.executable, "-c", code],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert process.stdout is not None
    assert process.stdout.readline().strip() == "ready"
    process.send_signal(signal.SIGTERM)
    stdout, stderr = process.communicate(timeout=5)

    assert process.returncode == 0, stderr
    assert "shutdown-set" in stdout


@pytest.mark.asyncio
async def test_process_event_routes_active_channel(monkeypatch) -> None:
    channel_id = uuid.uuid4()
    event = SimpleNamespace(chat_id=-100123)
    db = object()
    bot_client = object()
    handler = AsyncMock()

    monkeypatch.setattr(listener_main, "get_session", lambda _factory: _session_context(db))
    monkeypatch.setattr(listener_main, "handle_new_message", handler)

    await listener_main._process_event(
        event,
        {-100123: channel_id},
        session_factory=object(),
        bot_client=bot_client,
    )

    handler.assert_awaited_once_with(
        event,
        channel_id,
        telegram_channel_id=-100123,
        db=db,
        bot_client=bot_client,
    )


@pytest.mark.asyncio
async def test_process_event_ignores_unknown_channel(monkeypatch) -> None:
    handler = AsyncMock()
    monkeypatch.setattr(listener_main, "handle_new_message", handler)

    await listener_main._process_event(
        SimpleNamespace(chat_id=-100999),
        {},
        session_factory=object(),
        bot_client=object(),
    )

    handler.assert_not_awaited()


@pytest.mark.asyncio
async def test_process_event_waits_for_flood_limit(monkeypatch) -> None:
    event = SimpleNamespace(chat_id=-100123)
    sleep = AsyncMock()
    handler = AsyncMock(side_effect=FloodWaitError(request=None, capture=7))

    monkeypatch.setattr(
        listener_main,
        "get_session",
        lambda _factory: _session_context(object()),
    )
    monkeypatch.setattr(listener_main, "handle_new_message", handler)

    await listener_main._process_event(
        event,
        {-100123: uuid.uuid4()},
        session_factory=object(),
        bot_client=object(),
        sleep=sleep,
    )

    sleep.assert_awaited_once_with(7)


@pytest.mark.asyncio
async def test_process_event_contains_handler_error(monkeypatch, caplog) -> None:
    event = SimpleNamespace(chat_id=-100123)
    monkeypatch.setattr(
        listener_main,
        "get_session",
        lambda _factory: _session_context(object()),
    )
    monkeypatch.setattr(
        listener_main,
        "handle_new_message",
        AsyncMock(side_effect=RuntimeError("database unavailable")),
    )

    await listener_main._process_event(
        event,
        {-100123: uuid.uuid4()},
        session_factory=object(),
        bot_client=object(),
    )

    assert "Message handler error: database unavailable" in caplog.text


@pytest.mark.asyncio
async def test_run_until_shutdown_disconnects_both_clients() -> None:
    shutdown_event = asyncio.Event()
    shutdown_event.set()
    user_client = MagicMock()
    user_client.run_until_disconnected = AsyncMock()
    user_client.disconnect = AsyncMock()
    bot_client = MagicMock()
    bot_client.run_until_disconnected = AsyncMock()
    bot_client.disconnect = AsyncMock()
    refresh_task = asyncio.create_task(asyncio.Event().wait())

    await listener_main._run_until_shutdown(
        user_client,
        bot_client,
        refresh_task,
        shutdown_event,
    )

    assert refresh_task.cancelled()
    user_client.disconnect.assert_awaited_once_with()
    bot_client.disconnect.assert_awaited_once_with()


@pytest.mark.asyncio
async def test_start_clients_disconnects_user_when_bot_start_fails() -> None:
    user_client = MagicMock()
    user_client.start = AsyncMock()
    user_client.disconnect = AsyncMock()
    bot_client = MagicMock()
    bot_client.start = AsyncMock(side_effect=RuntimeError("bot unavailable"))
    bot_client.disconnect = AsyncMock()

    with pytest.raises(RuntimeError, match="bot unavailable"):
        await listener_main._start_clients(user_client, bot_client, "bot-token")

    user_client.disconnect.assert_awaited_once_with()
    bot_client.disconnect.assert_awaited_once_with()


@pytest.mark.asyncio
async def test_refresh_loop_replaces_channel_snapshot(monkeypatch) -> None:
    old_channel_id = uuid.uuid4()
    new_channel_id = uuid.uuid4()
    active_channels = {-100111: old_channel_id}
    shutdown_event = asyncio.Event()

    def load_channels(_db):
        shutdown_event.set()
        return {-100222: new_channel_id}

    monkeypatch.setattr(
        listener_main,
        "get_session",
        lambda _factory: _session_context(object()),
    )
    monkeypatch.setattr(listener_main, "load_active_channels", load_channels)

    await listener_main._refresh_loop(
        object(),
        active_channels,
        interval_seconds=300,
        shutdown_event=shutdown_event,
    )

    assert active_channels == {-100222: new_channel_id}


@pytest.mark.asyncio
async def test_refresh_loop_keeps_last_snapshot_on_database_error(
    monkeypatch,
    caplog,
) -> None:
    channel_id = uuid.uuid4()
    active_channels = {-100111: channel_id}
    shutdown_event = asyncio.Event()

    def load_channels(_db):
        shutdown_event.set()
        raise RuntimeError("database unavailable")

    monkeypatch.setattr(
        listener_main,
        "get_session",
        lambda _factory: _session_context(object()),
    )
    monkeypatch.setattr(listener_main, "load_active_channels", load_channels)

    await listener_main._refresh_loop(
        object(),
        active_channels,
        interval_seconds=300,
        shutdown_event=shutdown_event,
    )

    assert active_channels == {-100111: channel_id}
    assert "Channel refresh failed: database unavailable" in caplog.text
