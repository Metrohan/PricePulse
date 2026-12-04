import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.dependencies import get_current_user
from ..core.rate_limit import login_limiter
from ..core.security import (
    ACCESS_COOKIE_NAME,
    ACCESS_MAX_AGE,
    REFRESH_COOKIE_NAME,
    REFRESH_MAX_AGE,
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_token,
    verify_password,
)
from ..models.invitation import Invitation
from ..models.token import RefreshToken
from ..models.user import User
from ..schemas.auth import ChangePasswordRequest, LoginRequest, RegisterRequest, UserResponse
from ..core.config import settings

router = APIRouter(prefix="/auth", tags=["auth"])


def _cookie_secure() -> bool:
    return settings.app_env == "production"


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    secure = _cookie_secure()
    response.set_cookie(
        ACCESS_COOKIE_NAME,
        access_token,
        httponly=True,
        secure=secure,
        samesite="lax",
        max_age=ACCESS_MAX_AGE,
    )
    response.set_cookie(
        REFRESH_COOKIE_NAME,
        refresh_token,
        httponly=True,
        secure=secure,
        samesite="lax",
        max_age=REFRESH_MAX_AGE,
    )


def _clear_auth_cookies(response: Response) -> None:
    secure = _cookie_secure()
    response.delete_cookie(ACCESS_COOKIE_NAME, httponly=True, secure=secure, samesite="lax")
    response.delete_cookie(REFRESH_COOKIE_NAME, httponly=True, secure=secure, samesite="lax")


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, db: Session = Depends(get_db)) -> User:
    # Validate invite token
    try:
        token_uuid = uuid.UUID(data.invite_token)
    except ValueError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid invitation token format")

    invite = (
        db.query(Invitation)
        .filter(
            Invitation.token == token_uuid,
            Invitation.used_at.is_(None),
            Invitation.expires_at > datetime.now(timezone.utc),
        )
        .with_for_update()
        .first()
    )
    if not invite:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invitation token is invalid or expired")

    # Check uniqueness
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Username already taken")

    user = User(
        email=data.email,
        username=data.username,
        password_hash=hash_password(data.password),
        role=invite.role,
    )
    db.add(user)
    db.flush()  # populate user.id before updating invite

    invite.used_by = user.id
    invite.used_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=UserResponse)
def login(
    data: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> User:
    # Rate limit by client IP
    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"{client_ip}:{data.username.strip().casefold()}"
    if not login_limiter.is_allowed(rate_key):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many login attempts")

    user = (
        db.query(User)
        .filter(or_(User.email == data.username, User.username == data.username))
        .first()
    )

    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")

    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account is disabled")

    access_token = create_access_token(str(user.id), user.role.value)
    raw_refresh, refresh_hash = generate_refresh_token()

    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=refresh_hash,
            expires_at=datetime.now(timezone.utc)
            + timedelta(days=settings.refresh_token_expire_days),
        )
    )
    db.commit()

    _set_auth_cookies(response, access_token, raw_refresh)
    return user


@router.post("/refresh")
def refresh(
    response: Response,
    refresh_token: Optional[str] = Cookie(None, alias=REFRESH_COOKIE_NAME),
    db: Session = Depends(get_db),
) -> dict:
    if not refresh_token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Refresh token missing")

    db_token = (
        db.query(RefreshToken)
        .filter(
            RefreshToken.token_hash == hash_token(refresh_token),
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > datetime.now(timezone.utc),
        )
        .first()
    )
    if not db_token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired refresh token")

    user = db.get(User, db_token.user_id)
    if not user or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User unavailable")

    new_access = create_access_token(str(user.id), user.role.value)
    response.set_cookie(
        ACCESS_COOKIE_NAME,
        new_access,
        httponly=True,
        secure=_cookie_secure(),
        samesite="lax",
        max_age=ACCESS_MAX_AGE,
    )
    return {"message": "Token refreshed"}


@router.post("/logout")
def logout(
    response: Response,
    refresh_token: Optional[str] = Cookie(None, alias=REFRESH_COOKIE_NAME),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if refresh_token:
        db_token = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.token_hash == hash_token(refresh_token),
                RefreshToken.user_id == current_user.id,
            )
            .first()
        )
        if db_token:
            db_token.revoked_at = datetime.now(timezone.utc)
            db.commit()

    _clear_auth_cookies(response)
    return {"message": "Logged out"}


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.post("/change-password")
def change_password(
    data: ChangePasswordRequest,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if not verify_password(data.current_password, current_user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect")

    now = datetime.now(timezone.utc)
    current_user.password_hash = hash_password(data.new_password)
    db.query(RefreshToken).filter(
        RefreshToken.user_id == current_user.id,
        RefreshToken.revoked_at.is_(None),
    ).update({"revoked_at": now})

    access_token = create_access_token(str(current_user.id), current_user.role.value)
    raw_refresh, refresh_hash = generate_refresh_token()
    db.add(
        RefreshToken(
            user_id=current_user.id,
            token_hash=refresh_hash,
            expires_at=now + timedelta(days=settings.refresh_token_expire_days),
        )
    )
    db.commit()

    _set_auth_cookies(response, access_token, raw_refresh)
    return {"message": "Password changed"}
