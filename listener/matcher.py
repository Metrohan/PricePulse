"""
Match engine (ISS-009).

Evaluates incoming message text against all active TrackedProduct/MatchRule
rows and writes a Match row for each product whose rules fire.

Rule semantics (evaluated on normalized text):
  include  — at least one include keyword must appear (OR gate)
  required — ALL required keywords must appear (AND gate)
  exclude  — if ANY exclude keyword appears the product is rejected

A product matches when:
  - at least one include rule fires  (or the product has no include rules)
  - all required rules fire
  - no exclude rules fire
"""
import logging
import uuid
from typing import Optional

from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from models import Match, MatchRule, RuleType, TrackedProduct
from normalizer import normalize

logger = logging.getLogger(__name__)


def _load_active_products(db: Session) -> list[TrackedProduct]:
    return (
        db.query(TrackedProduct)
        .filter(TrackedProduct.is_active.is_(True))
        .all()
    )


def _load_rules(db: Session, product_id: uuid.UUID) -> list[MatchRule]:
    return (
        db.query(MatchRule)
        .filter(MatchRule.product_id == product_id)
        .all()
    )


def _evaluate(normalized_text: str, rules: list[MatchRule]) -> Optional[dict]:
    """
    Returns a dict of matched rule ids by type if the product matches,
    or None if it does not.
    """
    include_rules = [r for r in rules if r.rule_type == RuleType.include]
    required_rules = [r for r in rules if r.rule_type == RuleType.required]
    exclude_rules = [r for r in rules if r.rule_type == RuleType.exclude]

    # Veto: any exclude hit → reject immediately
    for r in exclude_rules:
        if normalize(r.value) in normalized_text:
            return None

    # Required: all must appear
    required_hits = []
    for r in required_rules:
        if normalize(r.value) in normalized_text:
            required_hits.append(str(r.id))
        else:
            return None  # missing a required keyword

    # Include: at least one must appear (if any include rules are defined)
    include_hits = []
    if include_rules:
        for r in include_rules:
            if normalize(r.value) in normalized_text:
                include_hits.append(str(r.id))
        if not include_hits:
            return None

    return {
        "include": include_hits,
        "required": required_hits,
    }


def run_matcher(
    db: Session,
    text: str,
    channel_id: uuid.UUID,
    telegram_message_id: int,
    telegram_channel_id: int = 0,
    caption: Optional[str] = None,
    photo_file_id: Optional[str] = None,
) -> int:
    """
    Evaluate text against all active products and persist matches.
    Returns the number of new Match rows written.
    """
    if not text.strip():
        return 0

    normalized = normalize(text)
    products = _load_active_products(db)
    written = 0

    # Private-channel URL format: t.me/c/{channel_without_minus}/{msg_id}
    abs_channel = abs(telegram_channel_id) if telegram_channel_id else 0
    message_url = f"https://t.me/c/{abs_channel}/{telegram_message_id}"

    for product in products:
        rules = _load_rules(db, product.id)
        if not rules:
            continue

        hit = _evaluate(normalized, rules)
        if hit is None:
            continue

        stmt = (
            pg_insert(Match.__table__)
            .values(
                id=uuid.uuid4(),
                user_id=product.user_id,
                product_id=product.id,
                channel_id=channel_id,
                telegram_message_id=telegram_message_id,
                message_url=message_url,
                caption=caption,
                photo_file_id=photo_file_id,
                matched_rules=hit,
            )
            .on_conflict_do_nothing(constraint="uq_match_user_product_channel_message")
        )
        result = db.execute(stmt)
        db.commit()
        if result.rowcount > 0:
            written += 1
            logger.info(
                "Match: product=%s user=%s msg=%d",
                product.id, product.user_id, telegram_message_id,
            )

    return written
