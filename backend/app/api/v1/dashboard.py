"""Dashboard route."""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.services.dashboard_analytics import build_dashboard
from app.services.financial_health import compute_financial_health
from app.services.forecast import forecast_cash_flow
from app.services.dates import parse_iso

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", summary="Aggregate dashboard data.")
def dashboard(
    period: str = Query("30d", pattern="^(7d|30d|90d|6m|1y|custom)$"),
    custom_start: Optional[str] = Query(None),
    custom_end: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    cs = parse_iso(custom_start)
    ce = parse_iso(custom_end)
    data = build_dashboard(db, user.id, period=period, custom_start=cs, custom_end=ce)
    # Compute or refresh health score so the dashboard always surfaces a real value.
    try:
        health = compute_financial_health(db, user.id, period_months=6)
    except Exception:
        health = None
    fcst = forecast_cash_flow(db, user.id, horizon_days=90, persist=False)
    return {
        **data,
        "financial_health": {
            "overall_score": (health or {}).get("overall_score", 0.0),
            "rating": (health or {}).get("rating", "fair"),
            "factors": (health or {}).get("factors", []),
            "explanation": (health or {}).get("explanation", ""),
        },
        "forecast": {
            "horizon_days": fcst["horizon_days"],
            "expected_income": fcst["expected_income"],
            "expected_expenses": fcst["expected_expenses"],
            "expected_savings": fcst["expected_savings"],
            "ending_balance_predicted": fcst["ending_balance_predicted"],
        },
    }
