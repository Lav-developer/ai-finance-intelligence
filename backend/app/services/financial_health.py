"""Financial health scoring service."""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta
from statistics import mean, pstdev
from typing import Dict, List

from sqlalchemy.orm import Session

from app.models import Account, RiskScore, Transaction
from app.services.dates import month_key

HEALTH_WEIGHTS = {
    "Cash Flow Stability": 0.20,
    "Savings Rate": 0.20,
    "Expense Control": 0.15,
    "Debt Burden": 0.15,
    "Liquidity": 0.15,
    "Income Stability": 0.15,
}


def compute_financial_health(db: Session, user_id: int, *, period_months: int = 6) -> Dict:
    today = date.today()
    start = today - timedelta(days=period_months * 30)
    tx = (
        db.query(Transaction)
        .filter(Transaction.user_id == user_id, Transaction.transaction_date >= start)
        .all()
    )
    accounts = db.query(Account).filter(Account.user_id == user_id).all()
    total_balance = sum(a.current_balance or 0.0 for a in accounts)

    months = max(1, period_months)
    monthly_income: Dict[str, float] = defaultdict(float)
    monthly_expenses: Dict[str, float] = defaultdict(float)
    for t in tx:
        m = month_key(t.transaction_date)
        if t.transaction_type == "income":
            monthly_income[m] += t.amount
        else:
            monthly_expenses[m] += t.amount
    avg_income = sum(monthly_income.values()) / months
    avg_expenses = sum(monthly_expenses.values()) / months

    components: Dict[str, Dict] = {}

    # ---- Cash Flow Stability
    cf_per_month = [
        monthly_income[m] - monthly_expenses.get(m, 0.0)
        for m in sorted(set(monthly_income) | set(monthly_expenses))
    ]
    if cf_per_month and any(cf != 0 for cf in cf_per_month):
        mu = mean(cf_per_month)
        sd = pstdev(cf_per_month) if len(cf_per_month) > 1 else 0.0
        cv = (sd / abs(mu)) if mu != 0 else (sd if sd > 0 else 1.0)
        score = max(0.0, min(100.0, 100 - cv * 50.0)) if mu > 0 else (50.0 if sd == 0 else 30.0)
        components["Cash Flow Stability"] = {
            "score": round(score, 1),
            "weight": HEALTH_WEIGHTS["Cash Flow Stability"],
            "explanation": f"Average monthly net cash flow ₹{mu:.0f}; volatility CV={cv:.2f}.",
        }
    else:
        components["Cash Flow Stability"] = {
            "score": 50.0,
            "weight": HEALTH_WEIGHTS["Cash Flow Stability"],
            "explanation": "Insufficient data to compute stability.",
        }

    # ---- Savings Rate
    if avg_income > 0:
        s_rate = (avg_income - avg_expenses) / avg_income
        if s_rate >= 0:
            s_score = max(0.0, min(100.0, 100.0 - max(0, 0.20 - s_rate) * 200.0))
        else:
            s_score = max(0.0, 50.0 + s_rate * 100.0)
        components["Savings Rate"] = {
            "score": round(s_score, 1),
            "weight": HEALTH_WEIGHTS["Savings Rate"],
            "explanation": (
                f"You saved {s_rate * 100.0:.1f}% of income over the last {months} months"
                " (target ≥ 20%)."
            ),
        }
    else:
        components["Savings Rate"] = {
            "score": 30.0,
            "weight": HEALTH_WEIGHTS["Savings Rate"],
            "explanation": "Income is too low or missing in this window.",
        }

    # ---- Expense Control
    months_sorted = sorted(monthly_expenses)
    if len(months_sorted) >= 2:
        x = list(range(len(months_sorted)))
        y = [monthly_expenses[m] for m in months_sorted]
        if sum(y) > 0:
            x_mean = mean(x)
            y_mean = mean(y)
            denom = sum((xi - x_mean) ** 2 for xi in x) or 1.0
            slope = sum((xi - x_mean) * (yi - y_mean) for xi, yi in zip(x, y)) / denom
            slope_pct = slope / max(1e-6, y_mean)
            ec_score = max(0.0, min(100.0, 100.0 - max(0.0, slope_pct * 100.0) * 1.2))
            components["Expense Control"] = {
                "score": round(ec_score, 1),
                "weight": HEALTH_WEIGHTS["Expense Control"],
                "explanation": (
                    "Expenses are trending "
                    + ("up" if slope_pct > 0 else "down")
                    + f" by ~{abs(slope_pct) * 100.0:.1f}% per month."
                ),
            }
        else:
            components["Expense Control"] = {
                "score": 50.0,
                "weight": HEALTH_WEIGHTS["Expense Control"],
                "explanation": "No expenses in window.",
            }
    else:
        components["Expense Control"] = {
            "score": 60.0,
            "weight": HEALTH_WEIGHTS["Expense Control"],
            "explanation": "Need at least 2 months of history.",
        }

    # ---- Debt Burden
    debt = sum(
        t.amount
        for t in tx
        if t.category in {"Loan Payment", "Bank Charges"} and t.transaction_type == "expense"
    )
    total_exp = sum(t.amount for t in tx if t.transaction_type == "expense") or 1.0
    debt_pct = debt / total_exp
    db_score = max(0.0, min(100.0, 100.0 - debt_pct * 250.0))
    components["Debt Burden"] = {
        "score": round(db_score, 1),
        "weight": HEALTH_WEIGHTS["Debt Burden"],
        "explanation": f"Loan/credit-related expenses are {debt_pct * 100.0:.1f}% of total expenses.",
    }

    # ---- Liquidity
    burn = avg_expenses / months
    if burn > 0:
        runway = total_balance / burn
    else:
        runway = float("inf")
    if runway == float("inf"):
        lq_score = 95.0
        expl = "Your balance covers expenses indefinitely at the current burn rate."
    else:
        lq_score = max(0.0, min(100.0, runway * 25.0))
        expl = (
            f"Liquid balance covers ~{runway:.1f} months of expenses at current burn"
            f" (₹{burn:.0f}/mo)."
        )
    components["Liquidity"] = {
        "score": round(lq_score, 1),
        "weight": HEALTH_WEIGHTS["Liquidity"],
        "explanation": expl,
    }

    # ---- Income Stability
    if monthly_income:
        values = list(monthly_income.values())
        mu = mean(values) if values else 0.0
        sd = pstdev(values) if len(values) > 1 else 0.0
        cv = (sd / mu) if mu > 0 else 1.0
        is_score = max(0.0, min(100.0, 100.0 - cv * 60.0))
        components["Income Stability"] = {
            "score": round(is_score, 1),
            "weight": HEALTH_WEIGHTS["Income Stability"],
            "explanation": f"Income CV={cv:.2f}; lower volatility → stronger stability.",
        }
    else:
        components["Income Stability"] = {
            "score": 30.0,
            "weight": HEALTH_WEIGHTS["Income Stability"],
            "explanation": "No income observed in window.",
        }

    overall = sum(c["score"] * c["weight"] for c in components.values())
    if overall >= 80:
        rating = "excellent"
    elif overall >= 65:
        rating = "good"
    elif overall >= 50:
        rating = "fair"
    else:
        rating = "poor"

    risk = RiskScore(
        user_id=user_id,
        overall_score=round(overall, 1),
        rating=rating,
        components=components,
        period_months=period_months,
        computed_at=datetime.utcnow(),
    )
    db.add(risk)
    db.commit()

    return {
        "overall_score": round(overall, 1),
        "rating": rating,
        "components": components,
        "explanation": _build_score_explanation(components, rating),
        "factors": _build_score_factors(components),
        "computed_at": risk.computed_at,
        "period_months": period_months,
    }


def _build_score_explanation(components: Dict[str, Dict], rating: str) -> str:
    strengths = [k for k, v in components.items() if v["score"] >= 75]
    weaknesses = [k for k, v in components.items() if v["score"] < 60]
    text = f"Your overall financial health is **{rating}**."
    if strengths:
        text += " Strengths: " + ", ".join(strengths) + "."
    if weaknesses:
        text += " Areas to improve: " + ", ".join(weaknesses) + "."
    return text


def _build_score_factors(components: Dict[str, Dict]) -> List[str]:
    factors: List[str] = []
    for k, v in components.items():
        factors.append(f"{k}: {v['score']:.0f}/100 — {v['explanation']}")
    return factors


def latest_health(db: Session, user_id: int) -> Dict:
    latest = (
        db.query(RiskScore)
        .filter(RiskScore.user_id == user_id)
        .order_by(RiskScore.computed_at.desc())
        .first()
    )
    if not latest:
        return compute_financial_health(db, user_id)
    return {
        "overall_score": latest.overall_score,
        "rating": latest.rating,
        "components": latest.components,
        "explanation": _build_score_explanation(latest.components, latest.rating),
        "factors": _build_score_factors(latest.components),
        "computed_at": latest.computed_at,
        "period_months": latest.period_months,
    }
