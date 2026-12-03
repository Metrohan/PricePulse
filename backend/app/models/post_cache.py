import uuid

from sqlalchemy import BigInteger, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin


class PostCache(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Deduplication cache for processed Telegram messages."""

    __tablename__ = "post_cache"
    __table_args__ = (
        UniqueConstraint(
            "channel_id",
            "telegram_message_id",
            name="uq_post_cache_channel_message",
        ),
        Index("ix_post_cache_channel_id", "channel_id"),
    )

    channel_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("channels.id", ondelete="CASCADE")
    )
    telegram_message_id: Mapped[int] = mapped_column(BigInteger)
    content_hash: Mapped[str] = mapped_column(String(64))  # SHA-256 hex

    # Alias for created_at semantics — "when was this message processed"
    # created_at inherited from CreatedAtMixin
