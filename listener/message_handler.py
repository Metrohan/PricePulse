"""
Processes incoming Telegram messages.

ISS-008: writes to post_cache (deduplication).
ISS-009: match engine call will be added here.
"""
import hashlib
import logging
import uuid

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from matcher import run_matcher
from models import PostCache
from notifier import notify_new_matches

logger = logging.getLogger(__name__)


def _content_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def extract_text(message) -> str:
    """Extract text or caption from a Telethon message object."""
    return (
        getattr(message, "raw_text", None)
        or getattr(message, "text", None)
        or getattr(message, "caption", None)
        or ""
    )


def store_to_cache(
    db: Session,
    channel_id: uuid.UUID,
    telegram_message_id: int,
    text: str,
) -> bool:
    """
    Insert message into post_cache.
    Returns True if newly inserted, False if duplicate (ON CONFLICT DO NOTHING).
    """
    stmt = (
        pg_insert(PostCache)
        .values(
            id=uuid.uuid4(),
            channel_id=channel_id,
            telegram_message_id=telegram_message_id,
            content_hash=_content_hash(text),
        )
        .on_conflict_do_nothing(constraint="uq_post_cache_channel_message")
    )
    result = db.execute(stmt)
    return result.rowcount > 0


async def handle_new_message(
    event,
    channel_id: uuid.UUID,
    telegram_channel_id: int,
    db: Session,
    bot_client=None,
) -> None:
    """
    Entry point called by the Telethon NewMessage handler.
    Stores message to post_cache; runs the match engine (ISS-009).
    """
    text = extract_text(event.message)
    msg_id = event.message.id
    caption = getattr(event.message, "caption", None) or text or None
    photo_file_id = getattr(event.message, "photo", None) and str(event.message.photo.id)
    media = getattr(event.message, "media", None)

    is_new = store_to_cache(db, channel_id, msg_id, text)
    if not is_new:
        logger.debug("Duplicate message %d — skipped", msg_id)
        if bot_client is not None:
            await notify_new_matches(
                db, bot_client, channel_id, msg_id, media=media
            )
        return

    logger.info("New message id=%d channel=%s len=%d", msg_id, channel_id, len(text))

    try:
        matched = run_matcher(
            db, text, channel_id, msg_id,
            telegram_channel_id=telegram_channel_id,
            caption=caption,
            photo_file_id=photo_file_id,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    if matched:
        logger.info("Message id=%d produced %d match(es)", msg_id, matched)
        if bot_client is not None:
            await notify_new_matches(
                db, bot_client, channel_id, msg_id, media=media
            )
