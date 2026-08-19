from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class TransactionCreate(BaseModel):
    transaction_date: date
    description: str = Field(min_length=1, max_length=255)
    amount: float = Field(gt=0)
    transaction_type: str = Field(pattern="^(income|expense)$")
    category: Optional[str] = Field(default=None, max_length=60)
    subcategory: Optional[str] = Field(default=None, max_length=60)
    merchant: Optional[str] = Field(default=None, max_length=80)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    account_id: Optional[int] = None
    notes: Optional[str] = None


class TransactionUpdate(BaseModel):
    transaction_date: Optional[date] = None
    description: Optional[str] = None
    amount: Optional[float] = None
    transaction_type: Optional[str] = Field(default=None, pattern="^(income|expense)$")
    category: Optional[str] = None
    subcategory: Optional[str] = None
    merchant: Optional[str] = None
    account_id: Optional[int] = None
    notes: Optional[str] = None
    is_anomaly: Optional[int] = None


class TransactionPublic(BaseModel):
    id: int
    user_id: int
    account_id: Optional[int] = None
    transaction_date: date
    description: str
    amount: float
    transaction_type: str
    category: Optional[str] = None
    subcategory: Optional[str] = None
    merchant: Optional[str] = None
    currency: str
    source: str
    confidence_score: Optional[float] = None
    classification_method: Optional[str] = None
    is_anomaly: int
    anomaly_score: Optional[float] = None
    anomaly_reason: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TransactionListResponse(BaseModel):
    items: List[TransactionPublic]
    total: int
    page: int
    page_size: int
    has_more: bool


class TransactionBulkUpdateRequest(BaseModel):
    ids: List[int]
    category: Optional[str] = None
    subcategory: Optional[str] = None
    merchant: Optional[str] = None
    confidence_score: Optional[float] = None
