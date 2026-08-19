"""Forecast endpoints."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.services.forecast import forecast_cash_flow

router = APIRouter(prefix="/forecast", tags=["forecast"])


@router.get("", summary="Forecast cash flow over a horizon.")
def forecast(
    horizon_days: int = Query(30, ge=7, le=365),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return forecast_cash_flow(db, user.id, horizon_days=horizon_days)
