import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.dependencies import require_admin
from ...models.enums import UserRole
from ...models.invitation import Invitation
from ...models.user import User

router = APIRouter(
    prefix="/admin/invitations",
    tags=["admin", "invitations"],
    dependencies=[Depends(require_admin)],
)


class InvitationCreate(BaseModel):
    role: UserRole = UserRole.member
    expires_in_hours: int = Field(default=72, ge=1, le=720)


class InvitationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    token: uuid.UUID
    role: UserRole
    expires_at: datetime
    used_at: Optional[datetime]
    created_at: datetime


@router.post("", response_model=InvitationResponse, status_code=status.HTTP_201_CREATED)
def create_invitation(
    data: InvitationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> Invitation:
    invite = Invitation(
        token=uuid.uuid4(),
        role=data.role,
        created_by=current_user.id,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=data.expires_in_hours),
    )
    db.add(invite)
    db.commit()
    db.refresh(invite)
    return invite


@router.get("", response_model=List[InvitationResponse])
def list_invitations(
    db: Session = Depends(get_db),
) -> List[Invitation]:
    return (
        db.query(Invitation)
        .order_by(Invitation.created_at.desc())
        .limit(50)
        .all()
    )
