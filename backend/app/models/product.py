import uuid

from sqlalchemy import Boolean, Enum as SAEnum, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin
from .enums import RuleType


class TrackedProduct(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "tracked_products"
    __table_args__ = (Index("ix_tracked_products_user_id", "user_id"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE")
    )
    name: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true"
    )


class MatchRule(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "match_rules"
    __table_args__ = (Index("ix_match_rules_product_id", "product_id"),)

    product_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("tracked_products.id", ondelete="CASCADE")
    )
    rule_type: Mapped[RuleType] = mapped_column(
        SAEnum(RuleType, name="ruletype", native_enum=True)
    )
    # Stored pre-normalized (ADR-003)
    value: Mapped[str] = mapped_column(String(200))
