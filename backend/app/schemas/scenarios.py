from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class ScenarioCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: Optional[str] = None
    inputs: Dict = Field(default_factory=dict)
    horizon_days: int = Field(default=90, ge=7, le=365)


class ScenarioUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    inputs: Optional[Dict] = None
    horizon_days: Optional[int] = Field(default=None, ge=7, le=365)


class ScenarioResult(BaseModel):
    base_balance: float
    new_balance: float
    base_savings_rate: float
    new_savings_rate: float
    base_runway_months: Optional[float] = None
    new_runway_months: Optional[float] = None
    income_delta: float
    expense_delta: float
    net_delta: float
    explanation: str
    warnings: List[str] = Field(default_factory=list)


class ScenarioPublic(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    inputs: Dict
    results: Dict
    horizon_days: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
