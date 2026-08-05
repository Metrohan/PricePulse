"""
Telegram notification service (ISS-010).

After the match engine writes Match rows, notify_new_matches() queries the
unnotified ones for a specific message, sends a Telegram message to each
user, and stamps notified_at.
"""
import logging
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

    sent = 0
    for match in matches:
        user = db.query(User).filter(User.id == match.user_id).first()
        if not user or not user.telegram_chat_id:
            logger.debug("User %s has no telegram_chat_id — skipping notification", match.user_id)
            continue

        product = db.query(TrackedProduct).filter(TrackedProduct.id == match.product_id).first()
        product_name = product.name if product else "Bilinmeyen ürün"

        text = format_notification(product_name, match.message_url, match.caption)

        try:
            await bot_client.send_message(
                user.telegram_chat_id,
                text,
                parse_mode="md",
            )
            match.notified_at = datetime.now(timezone.utc)
            db.flush()
            sent += 1
            logger.info(
                "Notification sent: user=%s product=%s msg=%d",
                match.user_id, match.product_id, telegram_message_id,
            )
        except Exception as exc:
            logger.error(
                "Failed to notify user=%s for match=%s: %s",
                match.user_id, match.id, exc,
            )

    if sent:
        db.commit()

    return sent
