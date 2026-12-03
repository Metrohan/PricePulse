"""
Tests for the match engine (ISS-009).
All DB operations roll back via the conftest savepoint fixture.
"""
import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from sqlalchemy.orm import Session

from matcher import _evaluate, run_matcher
from models import Match, MatchRule, RuleType, TrackedProduct


def _make_product(db: Session, user_id: uuid.UUID, name: str = "Test Product") -> TrackedProduct:
    p = TrackedProduct(id=uuid.uuid4(), user_id=user_id, name=name, is_active=True)
    db.add(p)
    db.flush()
    return p


def _make_rule(db: Session, product: TrackedProduct, rule_type: RuleType, value: str) -> MatchRule:
    r = MatchRule(id=uuid.uuid4(), product_id=product.id, rule_type=rule_type, value=value)
    db.add(r)
    db.flush()
    return r


def _stub_rule(rule_type: RuleType, value: str) -> SimpleNamespace:
    """Lightweight stub — avoids SQLAlchemy ORM instrumentation for pure-logic tests."""
    return SimpleNamespace(id=uuid.uuid4(), rule_type=rule_type, value=value)


class TestEvaluate:
    def test_include_hit(self) -> None:
        rules = [_stub_rule(RuleType.include, "iphone")]
        assert _evaluate("iphone 15 pro indirim", rules) is not None

    def test_include_miss(self) -> None:
        rules = [_stub_rule(RuleType.include, "samsung")]
        assert _evaluate("iphone 15 pro indirim", rules) is None

    def test_required_all_present(self) -> None:
        rules = [
            _stub_rule(RuleType.include, "iphone"),
            _stub_rule(RuleType.required, "iphone"),
            _stub_rule(RuleType.required, "indirim"),
        ]
        assert _evaluate("iphone 15 indirim var", rules) is not None

    def test_required_one_missing(self) -> None:
        rules = [
            _stub_rule(RuleType.required, "iphone"),
            _stub_rule(RuleType.required, "indirim"),
        ]
        assert _evaluate("iphone 15 pro", rules) is None

    def test_exclude_vetoes_match(self) -> None:
        rules = [
            _stub_rule(RuleType.include, "iphone"),
            _stub_rule(RuleType.exclude, "sahte"),
        ]
        assert _evaluate("iphone 15 sahte indirim", rules) is None

    def test_no_include_rules_do_not_match(self) -> None:
        rules = [_stub_rule(RuleType.required, "indirim")]
        assert _evaluate("büyük indirim var", rules) is None

    def test_turkish_normalisation(self) -> None:
        rules = [_stub_rule(RuleType.include, "İphone")]
        assert _evaluate("iphone 15 pro", rules) is not None

    def test_empty_rules_do_not_match(self) -> None:
        assert _evaluate("herhangi bir şey", []) is None


class TestRunMatcher:
    def test_no_products_returns_zero(self, db: Session, active_channel) -> None:
        count = run_matcher(db, "iphone indirim", active_channel.id, 1)
        assert count == 0

    def test_empty_text_returns_zero(self, db: Session, active_channel, test_user) -> None:
        _make_product(db, test_user.id)
        count = run_matcher(db, "   ", active_channel.id, 1)
        assert count == 0

    def test_matching_product_writes_match(self, db: Session, active_channel, test_user) -> None:
        p = _make_product(db, test_user.id, "iPhone")
        _make_rule(db, p, RuleType.include, "iphone")

        count = run_matcher(db, "iphone 15 pro büyük indirim", active_channel.id, 100)
        assert count == 1

        match = db.query(Match).filter(Match.product_id == p.id).first()
        assert match is not None
        assert match.channel_id == active_channel.id
        assert match.telegram_message_id == 100
        assert match.message_url.endswith("/100")

    def test_non_matching_product_writes_nothing(self, db: Session, active_channel, test_user) -> None:
        p = _make_product(db, test_user.id, "Samsung")
        _make_rule(db, p, RuleType.include, "samsung")

        count = run_matcher(db, "iphone 15 pro indirim", active_channel.id, 101)
        assert count == 0

    def test_excluded_product_not_written(self, db: Session, active_channel, test_user) -> None:
        p = _make_product(db, test_user.id, "iPhone no-fakes")
        _make_rule(db, p, RuleType.include, "iphone")
        _make_rule(db, p, RuleType.exclude, "ikinci el")

        count = run_matcher(db, "iphone 15 ikinci el fiyatı", active_channel.id, 102)
        assert count == 0

    def test_duplicate_message_not_written_twice(self, db: Session, active_channel, test_user) -> None:
        p = _make_product(db, test_user.id, "iPhone dup")
        _make_rule(db, p, RuleType.include, "iphone")

        run_matcher(db, "iphone indirim", active_channel.id, 200)
        count2 = run_matcher(db, "iphone indirim", active_channel.id, 200)
        assert count2 == 0

    def test_multiple_products_can_match(self, db: Session, active_channel, test_user) -> None:
        p1 = _make_product(db, test_user.id, "iPhone")
        _make_rule(db, p1, RuleType.include, "iphone")

        p2 = _make_product(db, test_user.id, "Laptop")
        _make_rule(db, p2, RuleType.include, "laptop")

        count = run_matcher(db, "iphone ve laptop indirimi", active_channel.id, 300)
        assert count == 2

    def test_matcher_does_not_commit_its_own_transaction(
        self, db: Session, active_channel, test_user, monkeypatch
    ) -> None:
        product = _make_product(db, test_user.id, "iPhone")
        _make_rule(db, product, RuleType.include, "iphone")
        commit = MagicMock()
        monkeypatch.setattr(db, "commit", commit)

        assert run_matcher(db, "iphone indirim", active_channel.id, 301) == 1
        commit.assert_not_called()

    def test_inactive_product_skipped(self, db: Session, active_channel, test_user) -> None:
        p = _make_product(db, test_user.id, "Inactive")
        p.is_active = False
        _make_rule(db, p, RuleType.include, "iphone")
        db.flush()

        count = run_matcher(db, "iphone 15 pro", active_channel.id, 400)
        assert count == 0

    def test_product_without_rules_skipped(self, db: Session, active_channel, test_user) -> None:
        _make_product(db, test_user.id, "No rules")
        count = run_matcher(db, "iphone indirim", active_channel.id, 500)
        assert count == 0

    def test_word_boundary_prevents_substring_false_positives(self) -> None:
        rules = [_stub_rule(RuleType.include, "ram")]
        assert _evaluate("bayram indirimi instagramda", rules) is None
        assert _evaluate("16gb ram indirim", rules) is not None

    def test_message_url_strips_minus_100_prefix_or_uses_username(
        self, db: Session, active_channel, test_user
    ) -> None:
        p = _make_product(db, test_user.id, "RAM")
        _make_rule(db, p, RuleType.include, "ram")

        assert run_matcher(db, "16gb ram", active_channel.id, 601, telegram_channel_id=-1003607152170) == 1
        m_priv = db.query(Match).filter_by(telegram_message_id=601).one()
        assert m_priv.message_url == "https://t.me/c/3607152170/601"

        active_channel.username = "firsatavla"
        db.flush()
        assert run_matcher(db, "32gb ram", active_channel.id, 602, telegram_channel_id=-1003607152170) == 1
        m_pub = db.query(Match).filter_by(telegram_message_id=602).one()
        assert m_pub.message_url == "https://t.me/firsatavla/602"

