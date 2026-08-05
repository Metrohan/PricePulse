import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from ..models.enums import RuleType


class RuleCreate(BaseModel):
    rule_type: RuleType
    value: str = Field(min_length=1, max_length=200)


class RuleResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    rule_type: RuleType
    value: str
    created_at: datetime


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    is_active: Optional[bool] = None


class ProductResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ProductDetailResponse(ProductResponse):
    rules: List[RuleResponse]
