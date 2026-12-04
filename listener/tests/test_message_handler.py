"""
Tests for message_handler using mocked Telethon event objects.
No real Telegram connection needed.
"""
import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.orm import Session

import message_handler
from message_handler import _content_hash, extract_text, handle_new_message, store_to_cache
from models import Channel, PostCache


def _fake_message(text: str = "", caption: str = "", msg_id: int = 1):
    """Build a minimal fake Telethon message."""
    msg = SimpleNamespace(text=text, caption=caption, id=msg_id)
    return SimpleNamespace(message=msg, chat_id=-1001111111111)


class TestContentHash:
    def test_deterministic(self) -> None:
        assert _content_hash("hello") == _content_hash("hello")

    def test_different_texts_differ(self) -> None:
        assert _content_hash("a") != _content_hash("b")

    def test_sha256_length(self) -> None:
        assert len(_content_hash("x")) == 64


class TestExtractText:
    def test_uses_text_when_present(self) -> None:
        event = _fake_message(text="hello")
        assert extract_text(event.message) == "hello"

    def test_falls_back_to_caption(self) -> None:
        event = _fake_message(caption="photo caption")
        assert extract_text(event.message) == "photo caption"

    def test_returns_empty_when_both_missing(self) -> None:
        event = _fake_message()
        assert extract_text(event.message) == ""


class TestStoreToCache:
    def test_new_message_returns_true(self, db: Session, active_channel: Channel) -> None:
        result = store_to_cache(db, active_channel.id, 42, "test text")
        assert result is True

    def test_duplicate_returns_false(self, db: Session, active_channel: Channel) -> None:
        store_to_cache(db, active_channel.id, 42, "test text")
        result = store_to_cache(db, active_channel.id, 42, "test text")
        assert result is False

    def test_same_msg_id_different_channel_ok(self, db: Session, test_user) -> None:
        ch1 = Channel(id=uuid.uuid4(), telegram_channel_id=-101, name="Ch1", is_active=True, added_by=test_user.id)
        ch2 = Channel(id=uuid.uuid4(), telegram_channel_id=-102, name="Ch2", is_active=True, added_by=test_user.id)
        db.add_all([ch1, ch2])
        db.flush()

        r1 = store_to_cache(db, ch1.id, 99, "msg")
        r2 = store_to_cache(db, ch2.id, 99, "msg")
        assert r1 is True
        assert r2 is True

    def test_different_msg_id_same_channel_ok(self, db: Session, active_channel: Channel) -> None:
        r1 = store_to_cache(db, active_channel.id, 1, "msg 1")
        r2 = store_to_cache(db, active_channel.id, 2, "msg 2")
        assert r1 is True
        assert r2 is True

    def test_stored_hash_matches_content(self, db: Session, active_channel: Channel) -> None:
        text = "iPhone 15 Pro indirim"
        store_to_cache(db, active_channel.id, 77, text)
        row = db.query(PostCache).filter(
            PostCache.channel_id == active_channel.id,
            PostCache.telegram_message_id == 77,
        ).first()
        assert row is not None
        assert row.content_hash == _content_hash(text)


class TestHandleNewMessage:
    @pytest.mark.asyncio
    async def test_matcher_failure_rolls_back_cache_claim(
        self, db: Session, active_channel: Channel, monkeypatch
    ) -> None:
        event = _fake_message(text="iphone indirim", msg_id=501)
        monkeypatch.setattr(
            message_handler, "run_matcher", MagicMock(side_effect=RuntimeError("boom"))
        )

        with pytest.raises(RuntimeError, match="boom"):
            await handle_new_message(
                event, active_channel.id, active_channel.telegram_channel_id, db
            )

        assert db.query(PostCache).filter_by(
            channel_id=active_channel.id, telegram_message_id=501
        ).first() is None

    @pytest.mark.asyncio
    async def test_duplicate_event_retries_pending_notification(
        self, db: Session, active_channel: Channel, monkeypatch
    ) -> None:
        event = _fake_message(text="iphone indirim", msg_id=502)
        store_to_cache(db, active_channel.id, 502, "iphone indirim")
        matcher = MagicMock()
        notifier = AsyncMock(return_value=1)
        monkeypatch.setattr(message_handler, "run_matcher", matcher)
        monkeypatch.setattr(message_handler, "notify_new_matches", notifier)
        bot = object()

        await handle_new_message(
            event,
            active_channel.id,
            active_channel.telegram_channel_id,
            db,
            bot_client=bot,
        )

        matcher.assert_not_called()
        notifier.assert_awaited_once_with(
            db, bot, active_channel.id, 502, media=None
        )

    @pytest.mark.asyncio
    async def test_handles_real_telethon_message_without_caption_attr(
        self, db: Session, active_channel: Channel, monkeypatch
    ) -> None:
        # Real Telethon Message objects have .text/.raw_text and NO .caption attribute.
        msg = SimpleNamespace(id=503, text="iphone 15 firsat", raw_text="iphone 15 firsat")
        event = SimpleNamespace(message=msg, chat_id=active_channel.telegram_channel_id)
        matcher = MagicMock(return_value=0)
        monkeypatch.setattr(message_handler, "run_matcher", matcher)

        await handle_new_message(
            event,
            active_channel.id,
            active_channel.telegram_channel_id,
            db,
            bot_client=None,
        )

        matcher.assert_called_once()
        assert matcher.call_args.kwargs["caption"] == "iphone 15 firsat"

    @pytest.mark.asyncio
    async def test_edited_message_reruns_matcher_for_cached_message(
        self, db: Session, active_channel: Channel, monkeypatch
    ) -> None:
        store_to_cache(db, active_channel.id, 504, "foto")
        event = _fake_message(text="foto + rtx 4060 indirimi", msg_id=504)
        matcher = MagicMock(return_value=1)
        notifier = AsyncMock(return_value=1)
        monkeypatch.setattr(message_handler, "run_matcher", matcher)
        monkeypatch.setattr(message_handler, "notify_new_matches", notifier)
        bot = object()

        await handle_new_message(
            event,
            active_channel.id,
            active_channel.telegram_channel_id,
            db,
            bot_client=bot,
            is_edit=True,
        )

        matcher.assert_called_once()
        notifier.assert_awaited_once_with(
            db, bot, active_channel.id, 504, media=None
        )


