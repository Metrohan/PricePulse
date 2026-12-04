import re
import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.dependencies import get_current_user
from ..core.normalizer import normalize
from ..models.enums import RuleType
from ..models.product import MatchRule, TrackedProduct
from ..models.user import User
from ..schemas.product import (
    ProductCreate,
    ProductDetailResponse,
    ProductResponse,
    ProductUpdate,
    RuleCreate,
    RuleResponse,
    TestMatchRequest,
    TestMatchResponse,
)

router = APIRouter(prefix="/products", tags=["products"])


def _own_product_or_404(product_id: uuid.UUID, user_id: uuid.UUID, db: Session) -> TrackedProduct:
    product = (
        db.query(TrackedProduct)
        .filter(TrackedProduct.id == product_id, TrackedProduct.user_id == user_id)
        .first()
    )
    if not product:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found")
    return product


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(
    data: ProductCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TrackedProduct:
    product = TrackedProduct(name=data.name, user_id=current_user.id)
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@router.get("", response_model=List[ProductResponse])
def list_products(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[TrackedProduct]:
    return (
        db.query(TrackedProduct)
        .filter(TrackedProduct.user_id == current_user.id, TrackedProduct.is_active.is_(True))
        .order_by(TrackedProduct.created_at.desc())
        .all()
    )


@router.get("/{product_id}", response_model=ProductDetailResponse)
def get_product(
    product_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    product = _own_product_or_404(product_id, current_user.id, db)
    rules = (
        db.query(MatchRule)
        .filter(MatchRule.product_id == product.id)
        .order_by(MatchRule.created_at)
        .all()
    )
    return {**product.__dict__, "rules": rules}


@router.patch("/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: uuid.UUID,
    data: ProductUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TrackedProduct:
    product = _own_product_or_404(product_id, current_user.id, db)
    if data.name is not None:
        product.name = data.name
    if data.is_active is not None:
        product.is_active = data.is_active
    db.commit()
    db.refresh(product)
    return product


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    product = _own_product_or_404(product_id, current_user.id, db)
    product.is_active = False
    db.commit()


@router.post("/{product_id}/rules", response_model=RuleResponse, status_code=status.HTTP_201_CREATED)
def add_rule(
    product_id: uuid.UUID,
    data: RuleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MatchRule:
    _own_product_or_404(product_id, current_user.id, db)
    rule = MatchRule(
        product_id=product_id,
        rule_type=data.rule_type,
        value=normalize(data.value),
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/{product_id}/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rule(
    product_id: uuid.UUID,
    rule_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    _own_product_or_404(product_id, current_user.id, db)
    rule = db.query(MatchRule).filter(
        MatchRule.id == rule_id, MatchRule.product_id == product_id
    ).first()
    if not rule:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Rule not found")
    db.delete(rule)
    db.commit()


def _contains_keyword(normalized_text: str, raw_keyword: str) -> bool:
    needle = normalize(raw_keyword)
    if not needle:
        return False
    return re.search(rf"(?<!\w){re.escape(needle)}(?!\w)", normalized_text) is not None


@router.post("/{product_id}/test-match", response_model=TestMatchResponse)
def test_match(
    product_id: uuid.UUID,
    data: TestMatchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TestMatchResponse:
    product = _own_product_or_404(product_id, current_user.id, db)
    rules = db.query(MatchRule).filter(MatchRule.product_id == product.id).all()
    normalized_text = normalize(data.text)

    include_rules = [r for r in rules if r.rule_type == RuleType.include]
    required_rules = [r for r in rules if r.rule_type == RuleType.required]
    exclude_rules = [r for r in rules if r.rule_type == RuleType.exclude]

    matched_exclude = [r.value for r in exclude_rules if _contains_keyword(normalized_text, r.value)]
    matched_required = [
        r.value for r in required_rules if _contains_keyword(normalized_text, r.value)
    ]
    missing_required = [
        r.value for r in required_rules if not _contains_keyword(normalized_text, r.value)
    ]
    matched_include = [r.value for r in include_rules if _contains_keyword(normalized_text, r.value)]

    if matched_exclude:
        matched = False
        reason = f"Hariç tut kuralı eledi: {', '.join(matched_exclude)}"
    elif missing_required:
        matched = False
        reason = f"Zorunlu kelime eksik: {', '.join(missing_required)}"
    elif not include_rules:
        matched = False
        reason = "En az bir 'içermeli' kuralı eklenmeli."
    elif not matched_include:
        matched = False
        reason = "Hiçbir 'içermeli' kuralı eşleşmedi."
    else:
        matched = True
        reason = f"Eşleşti ({', '.join(matched_include)})"

    return TestMatchResponse(
        matched=matched,
        matched_include=matched_include,
        matched_required=matched_required,
        missing_required=missing_required,
        matched_exclude=matched_exclude,
        reason=reason,
    )
