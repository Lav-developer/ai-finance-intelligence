from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ProfileCreate(BaseModel):
    user_type: str = Field(default="individual")
    currency_code: str = Field(default="INR", min_length=3, max_length=3)
    monthly_income_target: Optional[float] = None
    monthly_savings_target: Optional[float] = None
    financial_goal: Optional[str] = None
    risk_tolerance: Optional[str] = Field(default="moderate")


class ProfileUpdate(BaseModel):
    user_type: Optional[str] = None
    currency_code: Optional[str] = None
    monthly_income_target: Optional[float] = None
    monthly_savings_target: Optional[float] = None
    financial_goal: Optional[str] = None
    risk_tolerance: Optional[str] = None


class ProfilePublic(BaseModel):
    id: int
    user_type: str
    currency_code: str
    monthly_income_target: Optional[float] = None
    monthly_savings_target: Optional[float] = None
    financial_goal: Optional[str] = None
    risk_tolerance: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
