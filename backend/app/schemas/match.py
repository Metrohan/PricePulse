import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class MatchResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    product_id: uuid.UUID
    product_name: str
    channel_id: uuid.UUID
    channel_name: str
    telegram_message_id: int
    message_url: str
    caption: Optional[str]
    photo_file_id: Optional[str]
    matched_rules: dict
    notified_at: Optional[datetime]
    created_at: datetime
