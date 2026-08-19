from datetime import date
from typing import Dict, List, Optional

from pydantic import BaseModel


class CategoryBreakdownItem(BaseModel):
    category: str
    total: float
    percentage: float
    avg_per_month: float
    tx_count: int
    color: Optional[str] = None


class CategoryBreakdownResponse(BaseModel):
    period_start: date
    period_end: date
    items: List[CategoryBreakdownItem]
    total: float

    class Config:
        arbitrary_types_allowed = True


class MonthlyTrendItem(BaseModel):
    period: str
    income: float
    expenses: float
    net: float
    savings_rate: float


class MonthlyTrendResponse(BaseModel):
    items: List[MonthlyTrendItem]


class MerchantItem(BaseModel):
    merchant: str
    total: float
    avg_per_tx: float
    tx_count: int


class MerchantAnalysisResponse(BaseModel):
    items: List[MerchantItem]


class RecurringExpenseItem(BaseModel):
    merchant: str
    avg_amount: float
    occurrences: int
    cadence_days: float


class RecurringExpenseResponse(BaseModel):
    items: List[RecurringExpenseItem]


class ComparisonResponse(BaseModel):
    period_a_label: str
    period_b_label: str
    income_diff: float
    income_diff_pct: float
    expenses_diff: float
    expenses_diff_pct: float
    savings_diff: float
    top_changes: List[Dict]
