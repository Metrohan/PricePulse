import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin


class Match(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "matches"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "product_id",
            "channel_id",
            "telegram_message_id",
            name="uq_match_user_product_channel_message",
        ),
        # Covers the common query: user's matches ordered by date
        Index("ix_matches_user_created", "user_id", "created_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE")
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("tracked_products.id", ondelete="CASCADE")
    )
    channel_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("channels.id", ondelete="CASCADE")
    )
    telegram_message_id: Mapped[int] = mapped_column(BigInteger)
    message_url: Mapped[str] = mapped_column(String(512))
    caption: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    photo_file_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    # Which include/required values triggered the match
    matched_rules: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    notified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
