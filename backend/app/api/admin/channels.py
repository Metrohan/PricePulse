import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.dependencies import require_admin
from ...models.channel import Channel
from ...models.user import User
from ...schemas.channel import ChannelCreate, ChannelResponse, ChannelUpdate

router = APIRouter(
    prefix="/admin/channels",
    tags=["admin", "channels"],
    dependencies=[Depends(require_admin)],
)


@router.post("", response_model=ChannelResponse, status_code=status.HTTP_201_CREATED)
def create_channel(
    data: ChannelCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> Channel:
    if db.query(Channel).filter(Channel.telegram_channel_id == data.telegram_channel_id).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Channel already exists")

    channel = Channel(
        telegram_channel_id=data.telegram_channel_id,
        name=data.name,
        username=data.username,
        added_by=current_user.id,
    )
    db.add(channel)
    db.commit()
    db.refresh(channel)
    return channel


@router.get("", response_model=List[ChannelResponse])
def list_channels(db: Session = Depends(get_db)) -> List[Channel]:
    return db.query(Channel).order_by(Channel.name).all()


@router.patch("/{channel_id}", response_model=ChannelResponse)
def update_channel(
    channel_id: uuid.UUID,
    data: ChannelUpdate,
    db: Session = Depends(get_db),
) -> Channel:
    channel = db.get(Channel, channel_id)
    if not channel:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Channel not found")

    if data.name is not None:
        channel.name = data.name
    if data.is_active is not None:
        channel.is_active = data.is_active

    db.commit()
    db.refresh(channel)
    return channel


@router.delete("/{channel_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_channel(
    channel_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> None:
    channel = db.get(Channel, channel_id)
    if not channel:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Channel not found")

    db.delete(channel)
    db.commit()
