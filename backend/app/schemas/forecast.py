from datetime import date
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class ForecastPoint(BaseModel):
    date: date
    predicted_balance: float
    predicted_income: float
    predicted_expense: float
    lower_bound: Optional[float] = None
    upper_bound: Optional[float] = None


class ForecastResponse(BaseModel):
    horizon_days: int
    period_start: date
    period_end: date
    starting_balance: float
    expected_income: float
    expected_expenses: float
    expected_savings: float
    ending_balance_predicted: float
    confidence_lower: Optional[float] = None
    confidence_upper: Optional[float] = None
    runway_months_adjusted: Optional[float] = None
    points: List[ForecastPoint]
    methodology: str
    notes: List[str] = Field(default_factory=list)

    class Config:
        arbitrary_types_allowed = True
