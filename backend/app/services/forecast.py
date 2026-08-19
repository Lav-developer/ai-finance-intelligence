"""Cash-flow forecasting service."""
from __future__ import annotations

import math
from datetime import date, datetime, timedelta
from statistics import pstdev
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models import Account, Forecast, Transaction


def _json_safe(value: Any) -> Any:
    """Convert ``date``/``datetime`` to ISO strings so SQLAlchemy JSON serializer is happy."""
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_json_safe(v) for v in value]
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def forecast_cash_flow(
    db: Session, user_id: int, *, horizon_days: int = 30, persist: bool = True
) -> Dict:
    today = date.today()
    accounts = db.query(Account).filter(Account.user_id == user_id).all()
    starting_balance = sum(a.current_balance or 0.0 for a in accounts)
    tx = db.query(Transaction).filter(Transaction.user_id == user_id).all()
    if not tx:
        return _empty_forecast(horizon_days, today, starting_balance, "No transactions yet.")

    # Use last 12 weeks of data for seasonality.
    recent_start = max(min(t.transaction_date for t in tx), today - timedelta(weeks=12))
    recent_tx = [t for t in tx if t.transaction_date >= recent_start]
    if len(recent_tx) < 5:
        return _empty_forecast(
            horizon_days,
            today,
            starting_balance,
            "Not enough historical data to produce a reliable forecast.",
        )

    recent_income = [t.amount for t in recent_tx if t.transaction_type == "income"]
    recent_expense = [t.amount for t in recent_tx if t.transaction_type == "expense"]
    window_days = max(1, (today - recent_start).days)
    avg_daily_income = sum(recent_income) / window_days
    avg_daily_expense = sum(recent_expense) / window_days
    income_std = pstdev(recent_income) if len(recent_income) > 1 else 0.0
    expense_std = pstdev(recent_expense) if len(recent_expense) > 1 else 0.0

    # Group recent amounts by weekday for day-of-week seasonality.
    income_by_wd: Dict[int, List[float]] = {i: [] for i in range(7)}
    expense_by_wd: Dict[int, List[float]] = {i: [] for i in range(7)}
    for t in recent_tx:
        wd = t.transaction_date.weekday()
        if t.transaction_type == "income":
            income_by_wd[wd].append(t.amount)
        else:
            expense_by_wd[wd].append(t.amount)

    def dow_avg(arr_by_wd: Dict[int, List[float]], wd: int, fallback: float) -> float:
        values = arr_by_wd.get(wd, [])
        if values:
            return sum(values) / len(values)
        return fallback

    points: List[Dict] = []
    balance = starting_balance
    total_pred_income = 0.0
    total_pred_expense = 0.0

    for i in range(1, horizon_days + 1):
        d = today + timedelta(days=i)
        wd = d.weekday()
        day_of_month = d.day

        month_factor = 1.0 + 0.18 * math.sin((day_of_month / 30.0) * 2 * math.pi)
        weekend_factor = 1.18 if wd >= 5 else 1.0
        payday_factor = 1.15 if day_of_month <= 5 else 1.0

        dow_income = dow_avg(income_by_wd, wd, avg_daily_income)
        dow_expense = dow_avg(expense_by_wd, wd, avg_daily_expense)
        pred_income = max(0.0, dow_income * month_factor * payday_factor)
        pred_expense = max(0.0, dow_expense * month_factor * weekend_factor)
        balance += pred_income - pred_expense
        total_pred_income += pred_income
        total_pred_expense += pred_expense

        sigma = max(income_std, expense_std)
        band = sigma * 0.85 * math.sqrt(i / 30.0)
        points.append(
            {
                "date": d,
                "predicted_balance": round(balance, 2),
                "predicted_income": round(pred_income, 2),
                "predicted_expense": round(pred_expense, 2),
                "lower_bound": round(balance - band, 2),
                "upper_bound": round(balance + band, 2),
            }
        )

    expected_savings = total_pred_income - total_pred_expense
    methodology = (
        "Predicted cash flow is computed from your recent transactions. "
        "We estimate an average daily income and expense for each day of the week, "
        "then project forward with a mild monthly seasonality and an early-month "
        "payday adjustment. Uncertainty bands widen with horizon. Predictions are "
        "analytical estimates, not guarantees."
    )

    notes: List[str] = []
    if abs(expected_savings) < 1:
        notes.append(
            "Expected savings over this horizon are approximately zero — review your recurring expenses."
        )
    if total_pred_expense > avg_daily_expense * horizon_days * 1.2:
        notes.append(
            "Predicted expenses exceed your recent pace — review recent spikes in spending."
        )

    result = {
        "horizon_days": horizon_days,
        "period_start": today,
        "period_end": today + timedelta(days=horizon_days),
        "starting_balance": round(starting_balance, 2),
        "expected_income": round(total_pred_income, 2),
        "expected_expenses": round(total_pred_expense, 2),
        "expected_savings": round(expected_savings, 2),
        "ending_balance_predicted": round(balance, 2),
        "confidence_lower": round(
            balance - expense_std * math.sqrt(horizon_days / 30.0), 2
        ),
        "confidence_upper": round(
            balance + expense_std * math.sqrt(horizon_days / 30.0), 2
        ),
        "runway_months_adjusted": (
            round(starting_balance / max(1e-6, total_pred_expense / (horizon_days / 30.0)), 2)
            if total_pred_expense > 5
            else None
        ),
        "points": points,
        "methodology": methodology,
        "notes": notes,
    }

    if persist:
        f = Forecast(
            user_id=user_id,
            horizon_days=horizon_days,
            model_type="moving_average",
            period_start=result["period_start"],
            period_end=result["period_end"],
            starting_balance=result["starting_balance"],
            ending_balance_predicted=result["ending_balance_predicted"],
            expected_income=result["expected_income"],
            expected_expenses=result["expected_expenses"],
            expected_savings=result["expected_savings"],
            confidence_lower=result["confidence_lower"],
            confidence_upper=result["confidence_upper"],
            payload={
                "points": _json_safe(points),
                "methodology": methodology,
                "notes": notes,
            },
        )
        db.add(f)
        db.commit()
    return result


def _empty_forecast(horizon_days: int, today: date, starting_balance: float, reason: str) -> Dict:
    points = [
        {
            "date": today + timedelta(days=i),
            "predicted_balance": round(starting_balance, 2),
            "predicted_income": 0.0,
            "predicted_expense": 0.0,
            "lower_bound": round(starting_balance, 2),
            "upper_bound": round(starting_balance, 2),
        }
        for i in range(1, horizon_days + 1)
    ]
    return {
        "horizon_days": horizon_days,
        "period_start": today,
        "period_end": today + timedelta(days=horizon_days),
        "starting_balance": round(starting_balance, 2),
        "expected_income": 0.0,
        "expected_expenses": 0.0,
        "expected_savings": 0.0,
        "ending_balance_predicted": round(starting_balance, 2),
        "confidence_lower": round(starting_balance, 2),
        "confidence_upper": round(starting_balance, 2),
        "runway_months_adjusted": None,
        "points": points,
        "methodology": reason,
        "notes": [reason],
    }
