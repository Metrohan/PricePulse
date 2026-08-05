"""
Telegram notification service (ISS-010).

After the match engine writes Match rows, notify_new_matches() queries the
unnotified ones for a specific message, sends a Telegram message to each
user, and stamps notified_at.
"""
import logging
import asyncio
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from models import Match, TrackedProduct, User

logger = logging.getLogger(__name__)

_MSG_TEMPLATE = (
    "🔔 *Eşleşme bulundu!*\n\n"
    "*Ürün:* {product_name}\n"
    "*Mesaj:* {message_url}"
)


def format_notification(product_name: str, message_url: str, caption: Optional[str] = None) -> str:
    text = _MSG_TEMPLATE.format(product_name=product_name, message_url=message_url)
    if caption:
        text += f"\n\n_{caption[:200]}_"
    return text


async def notify_new_matches(
    db: Session,
    bot_client,
    channel_id,
    telegram_message_id: int,
    media=None,
    sleep=asyncio.sleep,
) -> int:
    """
    Find all unnotified Match rows for this channel+message, send a
    Telegram message to each user, and stamp notified_at.
    Returns the number of notifications sent.
    """
    matches = (
        db.query(Match)
        .filter(
            Match.channel_id == channel_id,
            Match.telegram_message_id == telegram_message_id,
            Match.notified_at.is_(None),
        )
        .all()
    )

    if not matches:
        return 0

    grouped: dict[object, list[Match]] = {}
    for match in matches:
        grouped.setdefault(match.user_id, []).append(match)

    sent = 0
    changed = False
    for user_id, user_matches in grouped.items():
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.telegram_chat_id:
            logger.debug("User %s has no telegram_chat_id — skipping notification", user_id)
            continue

        products = (
            db.query(TrackedProduct)
            .filter(TrackedProduct.id.in_([match.product_id for match in user_matches]))
            .all()
        )
        names_by_id = {product.id: product.name for product in products}
        product_names = [
            names_by_id.get(match.product_id, "Bilinmeyen ürün")
            for match in user_matches
        ]
        first_match = user_matches[0]

        text = format_notification(
            ", ".join(product_names), first_match.message_url, first_match.caption
        )

        delivered = False
        for attempt in range(3):
            try:
                if media is not None and any(m.photo_file_id for m in user_matches):
                    await bot_client.send_file(
                        user.telegram_chat_id,
                        media,
                        caption=text,
                        parse_mode="md",
                    )
                else:
                    await bot_client.send_message(
                        user.telegram_chat_id,
                        text,
                        parse_mode="md",
                    )
                delivered = True
                break
            except Exception as exc:
                if exc.__class__.__name__ in {
                    "UserIsBlockedError",
                    "ChatWriteForbiddenError",
                    "InputUserDeactivatedError",
                }:
                    user.telegram_chat_id = None
                    changed = True
                    logger.warning("Telegram binding cleared for unreachable user=%s", user_id)
                    break
                if attempt < 2:
                    await sleep(2 ** attempt)
                else:
                    logger.error(
                        "Failed to notify user=%s for message=%d after 3 attempts: %s",
                        user_id,
                        telegram_message_id,
                        exc,
                    )

        if delivered:
            notified_at = datetime.now(timezone.utc)
            for match in user_matches:
                match.notified_at = notified_at
            changed = True
            sent += 1
            logger.info(
                "Notification sent: user=%s products=%d msg=%d",
                user_id,
                len(user_matches),
                telegram_message_id,
            )

    if changed:
        db.commit()

    return sent
