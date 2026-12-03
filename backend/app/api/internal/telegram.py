"""
Internal endpoint called by the bot (listener) only.
Protected by X-Internal-Secret header — not part of the public API.
"""
import hmac
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...core.config import settings
from ...core.database import get_db
from ...models.token import TelegramLinkToken
from ...models.user import User

router = APIRouter(prefix="/internal/telegram", tags=["internal"])


def _require_bot_secret(x_internal_secret: str = Header(...)) -> None:
    if not hmac.compare_digest(x_internal_secret, settings.bot_internal_secret):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Forbidden")


class VerifyLinkRequest(BaseModel):
    token: str
    chat_id: int


@router.post(
    "/verify-link",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(_require_bot_secret)],
)
def verify_link(
    data: VerifyLinkRequest,
    db: Session = Depends(get_db),
) -> dict:
    link_token = (
        db.query(TelegramLinkToken)
        .filter(
            TelegramLinkToken.token == data.token,
            TelegramLinkToken.used_at.is_(None),
            TelegramLinkToken.expires_at > datetime.now(timezone.utc),
        )
        .with_for_update()
        .first()
    )
    if not link_token:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Token invalid or expired")

    user = db.get(User, link_token.user_id)
    if not user or not user.is_active:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "User unavailable")

    user.telegram_chat_id = data.chat_id
    link_token.used_at = datetime.now(timezone.utc)
    db.commit()

    return {"message": "Telegram account linked", "username": user.username}
