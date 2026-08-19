"""Aggregation queries powering the dashboard, analytics page and comparison views."""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from typing import Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Account, Transaction
from app.services.dates import (
    month_key,
    period_label,
    previous_period,
    range_dates,
)


def aggregate_income_expense_by_month(
    db: Session, user_id: int, *, start: date, end: date
) -> List[Dict]:
    rows = (
        db.query(
            func.strftime("%Y-%m", Transaction.transaction_date).label("period"),
            Transaction.transaction_type,
            func.sum(Transaction.amount),
        )
        .filter(
            Transaction.user_id == user_id,
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
        )
        .group_by("period", Transaction.transaction_type)
        .order_by("period")
        .all()
    )
    by_month: Dict[str, Dict[str, float]] = defaultdict(
        lambda: {"income": 0.0, "expenses": 0.0}
    )
    for period, ttype, total in rows:
        by_month[period][ttype] = float(total or 0.0)
    return [
        {
            "period": p,
            "income": round(by_month[p]["income"], 2),
            "expenses": round(by_month[p]["expenses"], 2),
            "net": round(by_month[p]["income"] - by_month[p]["expenses"], 2),
        }
        for p in sorted(by_month.keys())
    ]


def aggregate_category_breakdown(
    db: Session, user_id: int, *, start: date, end: date, type_filter: str = "expense"
) -> List[Dict]:
    rows = (
        db.query(
            func.coalesce(Transaction.category, "Uncategorized").label("cat"),
            func.sum(Transaction.amount),
            func.count(Transaction.id),
        )
        .filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == type_filter,
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
        )
        .group_by("cat")
        .order_by(func.sum(Transaction.amount).desc())
        .all()
    )
    total = sum(float(t or 0) for _, t, _ in rows)
    out = []
    for cat, total_amt, count in rows:
        pct = (float(total_amt) / total * 100.0) if total > 0 else 0.0
        out.append(
            {
                "category": cat,
                "total": round(float(total_amt), 2),
                "tx_count": int(count),
                "percentage": round(pct, 1),
            }
        )
    return out


def aggregate_cash_flow(
    db: Session,
    user_id: int,
    *,
    start: date,
    end: date,
    opening_balance: float = 0.0,
) -> List[Dict]:
    rows = (
        db.query(
            Transaction.transaction_date,
            Transaction.transaction_type,
            func.sum(Transaction.amount),
        )
        .filter(
            Transaction.user_id == user_id,
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
        )
        .group_by(Transaction.transaction_date, Transaction.transaction_type)
        .order_by(Transaction.transaction_date)
        .all()
    )
    by_day: Dict[date, Dict[str, float]] = defaultdict(
        lambda: {"in": 0.0, "out": 0.0}
    )
    for d, ttype, total in rows:
        if ttype == "income":
            by_day[d]["in"] = float(total or 0.0)
        else:
            by_day[d]["out"] = float(total or 0.0)
    pts: List[Dict] = []
    cur = start
    balance = opening_balance
    while cur <= end:
        inflow = by_day[cur]["in"]
        outflow = by_day[cur]["out"]
        balance += inflow - outflow
        pts.append(
            {
                "date": cur,
                "balance": round(balance, 2),
                "inflow": round(inflow, 2),
                "outflow": round(outflow, 2),
            }
        )
        cur += timedelta(days=1)
    return pts


def top_merchants(
    db: Session,
    user_id: int,
    *,
    start: date,
    end: date,
    type_filter: str = "expense",
    limit: int = 10,
) -> List[Dict]:
    rows = (
        db.query(
            func.coalesce(Transaction.merchant, Transaction.description).label("merchant"),
            func.sum(Transaction.amount),
            func.count(Transaction.id),
        )
        .filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == type_filter,
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
            Transaction.merchant.isnot(None),
        )
        .group_by("merchant")
        .order_by(func.sum(Transaction.amount).desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "merchant": m,
            "total": round(float(t or 0), 2),
            "tx_count": int(c),
            "avg_per_tx": round(float(t or 0) / max(1, int(c)), 2),
        }
        for m, t, c in rows
    ]


def largest_transactions(
    db: Session,
    user_id: int,
    *,
    start: date,
    end: date,
    limit: int = 10,
    type_filter: str = "expense",
) -> List[Dict]:
    rows = (
        db.query(Transaction)
        .filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == type_filter,
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
        )
        .order_by(Transaction.amount.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": t.id,
            "amount": t.amount,
            "description": t.description,
            "merchant": t.merchant,
            "category": t.category,
            "transaction_date": t.transaction_date.isoformat(),
            "currency": t.currency,
        }
        for t in rows
    ]


def _category_trends(
    db: Session,
    user_id: int,
    *,
    start: date,
    end: date,
    months: List[Dict],
) -> List[Dict]:
    if not months:
        return []
    rows = (
        db.query(
            func.strftime("%Y-%m", Transaction.transaction_date).label("period"),
            Transaction.category,
            func.sum(Transaction.amount),
        )
        .filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == "expense",
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
            Transaction.category.isnot(None),
        )
        .group_by("period", Transaction.category)
        .all()
    )
    series: Dict[str, Dict[str, float]] = defaultdict(dict)
    totals: Dict[str, float] = defaultdict(float)
    for period, cat, total in rows:
        if not cat:
            continue
        series[cat][period] = float(total or 0.0)
        totals[cat] += float(total or 0.0)
    sorted_cats = [c for c, _ in sorted(totals.items(), key=lambda kv: -kv[1])][:6]
    out = []
    periods = [m["period"] for m in months]
    for cat in sorted_cats:
        pts = [
            {"period": p, "value": round(series[cat].get(p, 0.0), 2)}
            for p in periods
        ]
        out.append({"category": cat, "points": pts})
    return out


def build_dashboard(
    db: Session,
    user_id: int,
    *,
    period: str,
    custom_start: Optional[date] = None,
    custom_end: Optional[date] = None,
) -> Dict:
    start, end = range_dates(period, custom_start, custom_end)

    all_tx = db.query(Transaction).filter(Transaction.user_id == user_id).all()
    total_income = sum(t.amount for t in all_tx if t.transaction_type == "income")
    total_expenses = sum(t.amount for t in all_tx if t.transaction_type == "expense")

    window_tx = [t for t in all_tx if start <= t.transaction_date <= end]
    window_income = sum(t.amount for t in window_tx if t.transaction_type == "income")
    window_expenses = sum(t.amount for t in window_tx if t.transaction_type == "expense")

    savings_rate = (
        ((total_income - total_expenses) / total_income * 100.0) if total_income > 0 else 0.0
    )

    if all_tx:
        first_date = min(t.transaction_date for t in all_tx)
        months_data = max(
            1,
            (date.today().year - first_date.year) * 12 + (date.today().month - first_date.month) + 1,
        )
    else:
        months_data = 1
    avg_monthly_income = total_income / months_data
    avg_monthly_expenses = total_expenses / months_data

    monthly = aggregate_income_expense_by_month(db, user_id, start=start, end=end)
    months_window = max(1, (end - start).days / 30.0)
    burn_rate = window_expenses / months_window

    accounts_balance = sum(
        (a.current_balance or 0.0)
        for a in db.query(Account).filter(Account.user_id == user_id).all()
    )
    runway_months: Optional[float]
    if burn_rate > 5:
        runway_months = max(0.0, accounts_balance / burn_rate)
    else:
        runway_months = None

    return {
        "range_start": start,
        "range_end": end,
        "kpi": {
            "total_income": round(total_income, 2),
            "total_expenses": round(total_expenses, 2),
            "net_cash_flow": round(total_income - total_expenses, 2),
            "savings_rate": round(savings_rate, 1),
            "avg_monthly_income": round(avg_monthly_income, 2),
            "avg_monthly_expenses": round(avg_monthly_expenses, 2),
            "current_balance": round(accounts_balance, 2),
            "burn_rate": round(burn_rate, 2),
            "runway_months": (
                None if runway_months is None else round(runway_months, 2)
            ),
            "tx_count": len(all_tx),
            "window_income": round(window_income, 2),
            "window_expenses": round(window_expenses, 2),
            "window_net": round(window_income - window_expenses, 2),
        },
        "income_vs_expense": monthly,
        "expense_breakdown": aggregate_category_breakdown(
            db, user_id, start=start, end=end, type_filter="expense"
        ),
        "cash_flow": aggregate_cash_flow(
            db,
            user_id,
            start=start,
            end=end,
            opening_balance=accounts_balance - (window_income - window_expenses),
        ),
        "monthly_trends": [
            {
                "period": m["period"],
                "income": m["income"],
                "expenses": m["expenses"],
                "savings": m["net"],
                "savings_rate": (
                    round(m["net"] / m["income"] * 100.0, 1) if m["income"] > 0 else 0.0
                ),
            }
            for m in monthly
        ],
        "category_trends": _category_trends(
            db, user_id, start=start, end=end, months=monthly
        ),
        "period_label": period_label(period),
    }


def period_comparison(
    db: Session, user_id: int, *, period: str = "30d"
) -> Dict:
    start, end = range_dates(period)
    p_start, p_end = previous_period(start, end)

    def window(s: date, e: date):
        rows = (
            db.query(Transaction)
            .filter(
                Transaction.user_id == user_id,
                Transaction.transaction_date >= s,
                Transaction.transaction_date <= e,
            )
            .all()
        )
        income = sum(t.amount for t in rows if t.transaction_type == "income")
        expenses = sum(t.amount for t in rows if t.transaction_type == "expense")
        by_cat: Dict[str, float] = defaultdict(float)
        for t in rows:
            if t.transaction_type == "expense" and t.category:
                by_cat[t.category] += t.amount
        return income, expenses, by_cat

    a_inc, a_exp, a_cat = window(start, end)
    b_inc, b_exp, b_cat = window(p_start, p_end)

    def pct(curr: float, prev: float) -> float:
        if prev == 0:
            return 0.0 if curr == 0 else 100.0
        return (curr - prev) / prev * 100.0

    changes = []
    for cat in set(list(a_cat.keys()) + list(b_cat.keys())):
        cur_v = a_cat.get(cat, 0.0)
        prv_v = b_cat.get(cat, 0.0)
        delta = cur_v - prv_v
        if abs(delta) < 0.01:
            continue
        changes.append(
            {
                "category": cat,
                "current_total": round(cur_v, 2),
                "previous_total": round(prv_v, 2),
                "delta": round(delta, 2),
                "delta_pct": round(pct(cur_v, prv_v), 1),
            }
        )
    changes.sort(key=lambda x: abs(x["delta"]), reverse=True)

    return {
        "period_a_label": f"{start.isoformat()} → {end.isoformat()}",
        "period_b_label": f"{p_start.isoformat()} → {p_end.isoformat()}",
        "income_diff": round(a_inc - b_inc, 2),
        "income_diff_pct": round(pct(a_inc, b_inc), 1),
        "expenses_diff": round(a_exp - b_exp, 2),
        "expenses_diff_pct": round(pct(a_exp, b_exp), 1),
        "savings_diff": round((a_inc - a_exp) - (b_inc - b_exp), 2),
        "top_changes": changes[:10],
    }
