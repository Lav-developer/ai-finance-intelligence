from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class AccountCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    account_type: str = Field(default="checking")
    institution: Optional[str] = Field(default=None, max_length=80)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    opening_balance: float = 0.0


class AccountUpdate(BaseModel):
    name: Optional[str] = None
    account_type: Optional[str] = None
    institution: Optional[str] = None
    currency: Optional[str] = None
    current_balance: Optional[float] = None


class AccountPublic(BaseModel):
    id: int
    user_id: int
    name: str
    account_type: str
    institution: Optional[str] = None
    currency: str
    opening_balance: float
    current_balance: float
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
