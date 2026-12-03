"""Loads and refreshes the active channel list from the database."""
import logging
import uuid

from sqlalchemy.orm import Session

from models import Channel

logger = logging.getLogger(__name__)


def load_active_channels(session: Session) -> dict[int, uuid.UUID]:
    """
    Returns {telegram_channel_id: db_channel_uuid} for all active channels.

    The mapping is used in two ways:
    - Keys (telegram_channel_id) for filtering incoming events
    - Values (db UUID) for the post_cache FK
    """
    channels = session.query(Channel).filter(Channel.is_active.is_(True)).all()
    mapping = {c.telegram_channel_id: c.id for c in channels}
    logger.info("Loaded %d active channel(s): %s", len(mapping), list(mapping.keys()))
    return mapping
