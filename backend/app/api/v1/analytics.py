"""Analytics endpoints."""
from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.services.dashboard_analytics import (
    aggregate_category_breakdown,
    aggregate_income_expense_by_month,
    largest_transactions,
    period_comparison,
    top_merchants,
)
from app.services.dates import range_dates

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/category-breakdown", summary="Category breakdown for a window.")
def category_breakdown(
    period: str = Query("30d", pattern="^(7d|30d|90d|6m|1y|custom)$"),
    type_filter: str = Query("expense", pattern="^(income|expense)$"),
    custom_start: Optional[date] = None,
    custom_end: Optional[date] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    start, end = range_dates(period, custom_start, custom_end)
    items = aggregate_category_breakdown(db, user.id, start=start, end=end, type_filter=type_filter)
    return {
        "period_start": start,
        "period_end": end,
        "total": round(sum(i["total"] for i in items), 2),
        "items": items,
    }


@router.get("/monthly-trends", summary="Monthly income/expense trend.")
def monthly_trends(
    period: str = Query("90d"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    start, end = range_dates(period)
    monthly = aggregate_income_expense_by_month(db, user.id, start=start, end=end)
    items = [
        {
            "period": m["period"],
            "income": m["income"],
            "expenses": m["expenses"],
            "net": m["net"],
            "savings_rate": round(m["net"] / m["income"] * 100.0, 1) if m["income"] > 0 else 0.0,
        }
        for m in monthly
    ]
    return {"items": items}


@router.get("/merchants", summary="Top merchants in a window.")
def merchants(
    period: str = Query("30d"),
    type_filter: str = Query("expense"),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    start, end = range_dates(period)
    return {"items": top_merchants(db, user.id, start=start, end=end, type_filter=type_filter, limit=limit)}


@router.get("/largest", summary="Largest transactions in a window.")
def largest(
    period: str = Query("30d"),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    start, end = range_dates(period)
    return {"items": largest_transactions(db, user.id, start=start, end=end, limit=limit)}


@router.get("/comparison", summary="Period-over-period comparison.")
def comparison(
    period: str = Query("30d"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return period_comparison(db, user.id, period=period)
