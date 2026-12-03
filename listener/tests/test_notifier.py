"""
Tests for the notification service (ISS-010).
Bot client is replaced with an AsyncMock so no real Telegram connection is needed.
"""
import asyncio
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from models import Channel, Match, TrackedProduct, User, UserRole
from notifier import format_notification, notify_new_matches


def _make_user(db: Session, *, chat_id: int = 99999) -> User:
    u = User(
        id=uuid.uuid4(),
        email=f"user-{uuid.uuid4().hex[:8]}@example.com",
        username=f"user-{uuid.uuid4().hex[:8]}",
        password_hash="$2b$12$placeholder",
        role=UserRole.member,
        is_active=True,
        telegram_chat_id=chat_id,
    )
    db.add(u)
    db.flush()
    return u


def _make_product(db: Session, user: User, name: str = "Test Ürün") -> TrackedProduct:
    p = TrackedProduct(id=uuid.uuid4(), user_id=user.id, name=name, is_active=True)
    db.add(p)
    db.flush()
    return p


def _make_match(
    db: Session,
    user: User,
    product: TrackedProduct,
    channel_id: uuid.UUID,
    msg_id: int = 1,
    message_url: str = "https://t.me/c/0/1",
    caption: str | None = None,
    notified: bool = False,
    photo_file_id: str | None = None,
) -> Match:
    m = Match(
        id=uuid.uuid4(),
        user_id=user.id,
        product_id=product.id,
        channel_id=channel_id,
        telegram_message_id=msg_id,
        message_url=message_url,
        caption=caption,
        photo_file_id=photo_file_id,
        matched_rules={},
        notified_at=datetime.now(timezone.utc) if notified else None,
    )
    db.add(m)
    db.flush()
    return m


class TestFormatNotification:
    def test_contains_product_name(self) -> None:
        text = format_notification("iPhone 15", "https://t.me/c/0/1")
        assert "iPhone 15" in text

    def test_contains_message_url(self) -> None:
        text = format_notification("iPhone 15", "https://t.me/c/0/1")
        assert "https://t.me/c/0/1" in text

    def test_caption_included_when_present(self) -> None:
        text = format_notification("iPhone 15", "https://t.me/c/0/1", caption="Büyük indirim!")
        assert "Büyük indirim!" in text

    def test_no_caption_when_none(self) -> None:
        text = format_notification("iPhone 15", "https://t.me/c/0/1", caption=None)
        assert text.count("\n\n") == 0 or "None" not in text

    def test_caption_truncated_at_200_chars(self) -> None:
        long_caption = "x" * 300
        text = format_notification("iPhone", "https://t.me/c/0/1", caption=long_caption)
        assert "x" * 201 not in text


class TestNotifyNewMatches:
    @pytest.mark.asyncio
    async def test_sends_message_to_user(self, db: Session, active_channel) -> None:
        user = _make_user(db, chat_id=12345)
        product = _make_product(db, user, "iPhone 15")
        _make_match(db, user, product, active_channel.id, msg_id=10)

        bot = AsyncMock()
        count = await notify_new_matches(db, bot, active_channel.id, 10)

        assert count == 1
        bot.send_message.assert_awaited_once()
        call_args = bot.send_message.call_args
        assert call_args[0][0] == 12345
        assert "iPhone 15" in call_args[0][1]

    @pytest.mark.asyncio
    async def test_stamps_notified_at(self, db: Session, active_channel) -> None:
        user = _make_user(db, chat_id=12346)
        product = _make_product(db, user)
        match = _make_match(db, user, product, active_channel.id, msg_id=20)

        bot = AsyncMock()
        await notify_new_matches(db, bot, active_channel.id, 20)

        db.refresh(match)
        assert match.notified_at is not None

    @pytest.mark.asyncio
    async def test_already_notified_skipped(self, db: Session, active_channel) -> None:
        user = _make_user(db, chat_id=12347)
        product = _make_product(db, user)
        _make_match(db, user, product, active_channel.id, msg_id=30, notified=True)

        bot = AsyncMock()
        count = await notify_new_matches(db, bot, active_channel.id, 30)

        assert count == 0
        bot.send_message.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_user_without_chat_id_skipped(self, db: Session, active_channel) -> None:
        user = _make_user(db, chat_id=None)
        user.telegram_chat_id = None
        product = _make_product(db, user)
        _make_match(db, user, product, active_channel.id, msg_id=40)

        bot = AsyncMock()
        count = await notify_new_matches(db, bot, active_channel.id, 40)

        assert count == 0
        bot.send_message.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_no_matches_returns_zero(self, db: Session, active_channel) -> None:
        bot = AsyncMock()
        count = await notify_new_matches(db, bot, active_channel.id, 999)
        assert count == 0

    @pytest.mark.asyncio
    async def test_send_error_does_not_raise(self, db: Session, active_channel) -> None:
        user = _make_user(db, chat_id=12348)
        product = _make_product(db, user)
        _make_match(db, user, product, active_channel.id, msg_id=50)

        bot = AsyncMock()
        bot.send_message.side_effect = Exception("Telegram error")

        # Should not raise — errors are logged and swallowed per-match
        count = await notify_new_matches(db, bot, active_channel.id, 50)
        assert count == 0

    @pytest.mark.asyncio
    async def test_multiple_users_both_notified(self, db: Session, active_channel) -> None:
        user1 = _make_user(db, chat_id=11111)
        user2 = _make_user(db, chat_id=22222)
        p1 = _make_product(db, user1, "iPhone")
        p2 = _make_product(db, user2, "Laptop")
        _make_match(db, user1, p1, active_channel.id, msg_id=60)
        _make_match(db, user2, p2, active_channel.id, msg_id=60)

        bot = AsyncMock()
        count = await notify_new_matches(db, bot, active_channel.id, 60)

        assert count == 2
        assert bot.send_message.await_count == 2

    @pytest.mark.asyncio
    async def test_multiple_products_for_one_user_send_one_combined_notification(
        self, db: Session, active_channel
    ) -> None:
        user = _make_user(db, chat_id=33333)
        phone = _make_product(db, user, "iPhone")
        laptop = _make_product(db, user, "Laptop")
        first = _make_match(db, user, phone, active_channel.id, msg_id=70)
        second = _make_match(db, user, laptop, active_channel.id, msg_id=70)

        bot = AsyncMock()
        count = await notify_new_matches(db, bot, active_channel.id, 70)

        assert count == 1
        bot.send_message.assert_awaited_once()
        sent_text = bot.send_message.call_args.args[1]
        assert "iPhone" in sent_text
        assert "Laptop" in sent_text
        assert first.notified_at is not None
        assert second.notified_at is not None

    @pytest.mark.asyncio
    async def test_transient_failure_retries_three_times(
        self, db: Session, active_channel
    ) -> None:
        user = _make_user(db, chat_id=44444)
        product = _make_product(db, user)
        _make_match(db, user, product, active_channel.id, msg_id=80)
        bot = AsyncMock()
        bot.send_message.side_effect = [RuntimeError("one"), RuntimeError("two"), None]
        sleep = AsyncMock()

        count = await notify_new_matches(
            db, bot, active_channel.id, 80, sleep=sleep
        )

        assert count == 1
        assert bot.send_message.await_count == 3
        assert [call.args[0] for call in sleep.await_args_list] == [1, 2]

    @pytest.mark.asyncio
    async def test_photo_media_uses_send_file(self, db: Session, active_channel) -> None:
        user = _make_user(db, chat_id=55555)
        product = _make_product(db, user)
        _make_match(
            db, user, product, active_channel.id, msg_id=90, photo_file_id="photo-1"
        )
        bot = AsyncMock()
        media = object()

        count = await notify_new_matches(
            db, bot, active_channel.id, 90, media=media
        )

        assert count == 1
        bot.send_file.assert_awaited_once()
        assert bot.send_file.call_args.args[:2] == (55555, media)
        bot.send_message.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_forbidden_error_clears_chat_binding(
        self, db: Session, active_channel
    ) -> None:
        class UserIsBlockedError(Exception):
            pass

        user = _make_user(db, chat_id=66666)
        product = _make_product(db, user)
        match = _make_match(db, user, product, active_channel.id, msg_id=100)
        bot = AsyncMock()
        bot.send_message.side_effect = UserIsBlockedError("blocked")

        count = await notify_new_matches(db, bot, active_channel.id, 100)

        assert count == 0
        assert bot.send_message.await_count == 1
        assert user.telegram_chat_id is None
        assert match.notified_at is None

    @pytest.mark.asyncio
    async def test_concurrent_sessions_send_one_notification(self, db: Session) -> None:
        """A second PostgreSQL session must wait, then observe acknowledged rows."""
        engine = db.get_bind().engine
        user_id = uuid.uuid4()
        product_id = uuid.uuid4()
        channel_id = uuid.uuid4()
        match_id = uuid.uuid4()
        telegram_channel_id = -(10**12 + user_id.int % 10**9)

        with Session(engine) as setup:
            setup.add(User(
                id=user_id,
                email=f"concurrent-{user_id.hex}@example.com",
                username=f"concurrent-{user_id.hex[:12]}",
                password_hash="$2b$12$placeholder",
                role=UserRole.member,
                is_active=True,
                telegram_chat_id=77777,
            ))
            setup.flush()
            setup.add(Channel(
                id=channel_id,
                telegram_channel_id=telegram_channel_id,
                name="Concurrency Channel",
                is_active=True,
                added_by=user_id,
            ))
            setup.add(TrackedProduct(
                id=product_id,
                user_id=user_id,
                name="Concurrent Product",
                is_active=True,
            ))
            setup.flush()
            setup.add(Match(
                id=match_id,
                user_id=user_id,
                product_id=product_id,
                channel_id=channel_id,
                telegram_message_id=700,
                message_url="https://t.me/c/0/700",
                matched_rules={},
            ))
            setup.commit()

        started = asyncio.Event()
        release = asyncio.Event()

        class BlockingBot:
            def __init__(self) -> None:
                self.calls = 0

            async def send_message(self, *_args, **_kwargs) -> None:
                self.calls += 1
                call_number = self.calls
                if call_number == 1:
                    started.set()
                    await asyncio.wait_for(release.wait(), timeout=3)

        bot = BlockingBot()
        first_session = Session(engine)
        second_session = Session(engine)
        # Prevent the old blocking implementation from hanging the test suite;
        # the non-blocking implementation never reaches this timeout.
        second_session.execute(text("SET LOCAL statement_timeout = '500ms'"))

        try:
            first = asyncio.create_task(
                notify_new_matches(first_session, bot, channel_id, 700)
            )
            await asyncio.wait_for(started.wait(), timeout=3)
            second = asyncio.create_task(
                notify_new_matches(second_session, bot, channel_id, 700)
            )
            await asyncio.sleep(0.1)
            assert not second.done()
            release.set()
            assert await asyncio.wait_for(first, timeout=5) == 1
            assert await asyncio.wait_for(second, timeout=5) == 0
            assert bot.calls == 1
        finally:
            release.set()
            first_session.close()
            second_session.close()
            with Session(engine) as cleanup:
                cleanup.query(Match).filter(Match.id == match_id).delete()
                cleanup.query(TrackedProduct).filter(
                    TrackedProduct.id == product_id
                ).delete()
                cleanup.query(Channel).filter(Channel.id == channel_id).delete()
                cleanup.query(User).filter(User.id == user_id).delete()
                cleanup.commit()


class TestHtmlFormattingAndPhotoFallback:
    def test_format_notification_escapes_html_and_preserves_underscores(self) -> None:
        text = format_notification(
            "ASUS_RTX <4060>",
            "https://t.me/firsatavla/1",
            caption="Fiyat: 10_000 TL & *indirim*",
        )
        assert "ASUS_RTX &lt;4060&gt;" in text
        assert "10_000 TL &amp; *indirim*" in text
        assert "<b>" in text

    @pytest.mark.asyncio
    async def test_photo_send_failure_falls_back_to_text_message(
        self, db: Session, active_channel
    ) -> None:
        user = _make_user(db, chat_id=55555)
        product = _make_product(db, user, "SSD")
        match = _make_match(
            db, user, product, active_channel.id, msg_id=800, photo_file_id="12345"
        )

        bot = AsyncMock()
        bot.send_file.side_effect = RuntimeError("FILE_REFERENCE_INVALID")
        count = await notify_new_matches(
            db, bot, active_channel.id, 800, media=object(), sleep=AsyncMock()
        )

        assert count == 1
        bot.send_message.assert_awaited_once()
        assert bot.send_message.call_args.kwargs.get("parse_mode") == "html"
        db.refresh(match)
        assert match.notified_at is not None

