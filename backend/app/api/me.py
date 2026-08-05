import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.database import get_db
from ..core.dependencies import get_current_user
from ..models.token import TelegramLinkToken
from ..models.user import User

router = APIRouter(prefix="/me", tags=["me"])

_LINK_TOKEN_TTL_MINUTES = 10


class LinkTokenResponse(BaseModel):
    token: str
    deep_link: str
    expires_in_seconds: int


@router.post("/telegram/link-token", response_model=LinkTokenResponse)
def create_link_token(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    # Invalidate any existing unused tokens for this user
    db.query(TelegramLinkToken).filter(
        TelegramLinkToken.user_id == current_user.id,
        TelegramLinkToken.used_at.is_(None),
    ).delete(synchronize_session=False)

    token_str = str(uuid.uuid4())
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=_LINK_TOKEN_TTL_MINUTES)

    db.add(TelegramLinkToken(
        user_id=current_user.id,
        token=token_str,
        expires_at=expires_at,
    ))
    db.commit()

    deep_link = f"https://t.me/{settings.bot_username}?start={token_str}"
    return {
        "token": token_str,
        "deep_link": deep_link,
        "expires_in_seconds": _LINK_TOKEN_TTL_MINUTES * 60,
    }


@router.delete("/telegram", status_code=status.HTTP_204_NO_CONTENT)
def unlink_telegram(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    current_user.telegram_chat_id = None
    db.commit()
