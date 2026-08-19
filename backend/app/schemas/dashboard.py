from datetime import date
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class DashboardKPI(BaseModel):
    total_income: float
    total_expenses: float
    net_cash_flow: float
    savings_rate: float
    avg_monthly_income: float
    avg_monthly_expenses: float
    current_balance: float
    burn_rate: float
    financial_health_score: float
    financial_health_rating: str
    runway_months: Optional[float] = None
    tx_count: int


class DashboardIncomeExpensePoint(BaseModel):
    period: str  # e.g. "2024-03"
    income: float
    expenses: float
    net: float


class DashboardCategorySlice(BaseModel):
    name: str
    value: float
    color: Optional[str] = None


class DashboardCashFlowPoint(BaseModel):
    date: date
    balance: float
    inflow: float
    outflow: float


class DashboardMonthlyTrend(BaseModel):
    period: str
    income: float
    expenses: float
    savings: float
    savings_rate: float


class DashboardCategoryTrend(BaseModel):
    category: str
    points: List[Dict[str, float]]  # [{"period": "...", "value": ...}]

    class Config:
        arbitrary_types_allowed = True


class DashboardResponse(BaseModel):
    range_start: date
    range_end: date
    kpi: DashboardKPI
    income_vs_expense: List[DashboardIncomeExpensePoint]
    expense_breakdown: List[DashboardCategorySlice]
    cash_flow: List[DashboardCashFlowPoint]
    monthly_trends: List[DashboardMonthlyTrend]
    category_trends: List[DashboardCategoryTrend]
    period_label: str

    class Config:
        arbitrary_types_allowed = True
