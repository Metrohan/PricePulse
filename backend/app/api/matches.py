import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.dependencies import get_current_user
from ..models.channel import Channel
from ..models.match import Match
from ..models.product import TrackedProduct
from ..models.user import User
from ..schemas.match import MatchResponse

router = APIRouter(prefix="/matches", tags=["matches"])

_MAX_PER_PAGE = 100
_DEFAULT_PER_PAGE = 50


@router.get("", response_model=List[MatchResponse])
def list_matches(
    product_id: Optional[uuid.UUID] = Query(default=None),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=_DEFAULT_PER_PAGE, ge=1, le=_MAX_PER_PAGE),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[MatchResponse]:
    query = (
        db.query(Match, TrackedProduct.name, Channel.name)
        .join(TrackedProduct, Match.product_id == TrackedProduct.id)
        .join(Channel, Match.channel_id == Channel.id)
        .filter(Match.user_id == current_user.id)
    )

    if product_id is not None:
        query = query.filter(Match.product_id == product_id)

    query = query.order_by(
        Match.created_at.desc(),
        Match.telegram_message_id.desc(),
        Match.id.desc(),
    )
    query = query.offset((page - 1) * per_page).limit(per_page)

    rows = query.all()

    results = []
    for match, product_name, channel_name in rows:
        results.append(
            MatchResponse(
                id=match.id,
                product_id=match.product_id,
                product_name=product_name,
                channel_id=match.channel_id,
                channel_name=channel_name,
                telegram_message_id=match.telegram_message_id,
                message_url=match.message_url,
                caption=match.caption,
                photo_file_id=match.photo_file_id,
                matched_rules=match.matched_rules,
                notified_at=match.notified_at,
                created_at=match.created_at,
            )
        )

    return results
