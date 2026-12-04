"""
Telegram listener service.

Runs two Telethon clients in the same event loop:
- user_client  : user account (MTProto) — reads joined channels
- bot_client   : bot account — handles /start command and sends notifications

Channel list is loaded from DB at startup and refreshed every
RULE_REFRESH_INTERVAL_SECONDS (default 300).
"""
import asyncio
import logging
import signal
import sys

from telethon import TelegramClient, events
from telethon.errors import FloodWaitError
from telethon.sessions import MemorySession

from bot_handler import register_bot_handlers
from channel_loader import load_active_channels
from config import load_config
from db import get_session, make_session_factory
from message_handler import handle_new_message

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [listener] %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)

_shutdown = asyncio.Event()


def _handle_signal(sig: int, _frame: object) -> None:
    logger.info("Signal %s received — shutting down", sig)
    _shutdown.set()


async def _process_event(
    event,
    active_channels: dict,
    session_factory,
    bot_client,
    sleep=asyncio.sleep,
    is_edit: bool = False,
) -> None:
    """Route one Telethon event without letting handler failures stop the client."""
    chat_id = event.chat_id
    channel_db_id = active_channels.get(chat_id)
    if channel_db_id is None:
        return

    try:
        with get_session(session_factory) as db:
            kwargs: dict = {
                "telegram_channel_id": chat_id,
                "db": db,
                "bot_client": bot_client,
            }
            if is_edit:
                kwargs["is_edit"] = True
            await handle_new_message(event, channel_db_id, **kwargs)
    except FloodWaitError as exc:
        logger.warning("FloodWaitError — sleeping %ds", exc.seconds)
        await sleep(exc.seconds)
    except Exception as exc:
        logger.error("Message handler error: %s", exc)


async def _refresh_loop(
    session_factory,
    active_channels: dict,
    interval_seconds: int,
    shutdown_event: asyncio.Event | None = None,
) -> None:
    """Periodically reload the active channel list from DB."""
    stop_event = shutdown_event or _shutdown
    while not stop_event.is_set():
        try:
            with get_session(session_factory) as db:
                new_mapping = load_active_channels(db)
            active_channels.clear()
            active_channels.update(new_mapping)
        except Exception as exc:
            logger.error("Channel refresh failed: %s", exc)

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval_seconds)
        except asyncio.TimeoutError:
            pass


async def _run_until_shutdown(
    user_client,
    bot_client,
    refresh_task: asyncio.Task,
    shutdown_event: asyncio.Event,
) -> None:
    """Wait for shutdown or client exit, then cancel tasks and disconnect clients."""
    tasks = [
        asyncio.create_task(user_client.run_until_disconnected()),
        asyncio.create_task(bot_client.run_until_disconnected()),
        asyncio.create_task(shutdown_event.wait()),
        refresh_task,
    ]

    try:
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    finally:
        logger.info("Shutting down")
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await user_client.disconnect()
        await bot_client.disconnect()
        logger.info("Listener stopped")


async def _start_clients(user_client, bot_client, bot_token: str) -> None:
    """Start both clients and clean up partial startup on failure."""
    try:
        await user_client.start()
        await bot_client.start(bot_token=bot_token)
    except Exception:
        await user_client.disconnect()
        await bot_client.disconnect()
        raise


async def main() -> None:
    signal.signal(signal.SIGTERM, _handle_signal)
    signal.signal(signal.SIGINT, _handle_signal)

    config = load_config()
    session_factory = make_session_factory(config.database_url)

    # {telegram_channel_id: db_channel_uuid} — shared mutable dict
    active_channels: dict = {}
    with get_session(session_factory) as db:
        active_channels.update(load_active_channels(db))

    # --- User client ---
    user_client = TelegramClient(
        config.session_path,
        config.telethon_api_id,
        config.telethon_api_hash,
    )

    @user_client.on(events.NewMessage)
    async def on_message(event) -> None:
        await _process_event(
            event,
            active_channels,
            session_factory,
            bot_client,
        )

    @user_client.on(events.MessageEdited)
    async def on_message_edited(event) -> None:
        await _process_event(
            event,
            active_channels,
            session_factory,
            bot_client,
            is_edit=True,
        )

    # --- Bot client ---
    bot_client = TelegramClient(
        MemorySession(),
        config.telethon_api_id,
        config.telethon_api_hash,
    )
    register_bot_handlers(
        bot_client,
        config.bot_internal_url,
        config.bot_internal_secret,
        session_factory=session_factory,
    )

    logger.info("Starting user client and bot client")
    await _start_clients(user_client, bot_client, config.telegram_bot_token)
    logger.info("Both clients connected — listening")

    refresh_task = asyncio.create_task(
        _refresh_loop(
            session_factory,
            active_channels,
            config.rule_refresh_interval_seconds,
            _shutdown,
        )
    )

    await _run_until_shutdown(user_client, bot_client, refresh_task, _shutdown)


if __name__ == "__main__":
    asyncio.run(main())
