import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ChannelCreate(BaseModel):
    telegram_channel_id: int
    name: str = Field(min_length=1, max_length=255)
    username: Optional[str] = Field(default=None, max_length=100)


class ChannelUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    is_active: Optional[bool] = None


class ChannelResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    telegram_channel_id: int
    name: str
    username: Optional[str]
    is_active: bool
    added_by: uuid.UUID
    added_at: datetime
