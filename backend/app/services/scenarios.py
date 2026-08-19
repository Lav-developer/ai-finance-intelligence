"""What-if scenario simulator."""
from __future__ import annotations

from typing import Dict, List

from sqlalchemy.orm import Session

from app.services.forecast import forecast_cash_flow


def _horizon_monthly(base: Dict, horizon_days: int) -> float:
    horizon_factor = horizon_days / 30.0
    return base.get("expected_expenses", 0.0) / max(1.0, horizon_factor) if horizon_factor else 0.0


def simulate_scenario(db: Session, user_id: int, *, inputs: Dict, horizon_days: int = 90) -> Dict:
    base = forecast_cash_flow(db, user_id, horizon_days=horizon_days, persist=False)
    base_monthly_income = (
        base["expected_income"] / max(1.0, horizon_days / 30.0)
        if horizon_days >= 30
        else base["expected_income"]
    )
    base_monthly_expense = (
        base["expected_expenses"] / max(1.0, horizon_days / 30.0)
        if horizon_days >= 30
        else base["expected_expenses"]
    )
    base_monthly_savings = base_monthly_income - base_monthly_expense
    base_savings_rate = (
        base_monthly_savings / base_monthly_income * 100.0 if base_monthly_income > 0 else 0.0
    )
    base_balance = base["ending_balance_predicted"]
    accounts = (
        db.query(__import__("app.models", fromlist=["Account"]).Account)
        .filter(__import__("app.models", fromlist=["Account"]).Account.user_id == user_id)
        .all()
    )
    starting_balance = sum((a.current_balance or 0.0) for a in accounts)
    burn = max(base_monthly_expense, 1e-3)
    base_runway_months = starting_balance / burn if burn > 5 else None

    # ----- Parse scenario deltas
    income_pct = float(inputs.get("monthly_income_pct", inputs.get("income_pct", 0.0)) or 0.0)
    expense_pct = float(inputs.get("monthly_expense_pct", inputs.get("expense_pct", 0.0)) or 0.0)
    rent_delta = float(inputs.get("rent_delta", inputs.get("housing_delta", 0.0)) or 0.0)
    food_delta_pct = float(inputs.get("food_pct", 0.0) or 0.0)
    extra_savings = float(inputs.get("extra_savings", 0.0) or 0.0)
    category_pct = inputs.get("category_pct") or {}  # dict: category → percent
    category_delta = inputs.get("category_delta") or {}  # dict: category → absolute

    new_monthly_income = base_monthly_income * (1.0 + income_pct / 100.0)
    new_monthly_expense = base_monthly_expense * (1.0 + expense_pct / 100.0)
    new_monthly_expense += rent_delta  # treat as absolute monthly delta
    new_monthly_expense += base_monthly_expense * (food_delta_pct / 100.0)  # heuristic allocation
    new_monthly_expense -= extra_savings

    # Per-category deltas (rough — applied on top of base using weights).
    category_totals: Dict[str, float] = {}
    for t in (
        db.query(__import__("app.models", fromlist=["Transaction"]).Transaction)
        .filter(__import__("app.models", fromlist=["Transaction"]).Transaction.user_id == user_id)
        .all()
    ):
        if t.transaction_type == "expense" and t.category:
            category_totals[t.category] = category_totals.get(t.category, 0.0) + t.amount
    total_exp = sum(category_totals.values()) or 1.0
    for cat, pct in category_pct.items():
        share = category_totals.get(cat, 0.0) / total_exp
        new_monthly_expense += base_monthly_expense * share * (float(pct) / 100.0)
    for cat, delta in category_delta.items():
        new_monthly_expense += float(delta)

    horizon_factor = horizon_days / 30.0
    new_income_total = new_monthly_income * horizon_factor
    new_expense_total = new_monthly_expense * horizon_factor
    new_balance = starting_balance + (new_income_total - new_expense_total)
    new_savings = new_income_total - new_expense_total
    new_monthly_savings = new_monthly_income - new_monthly_expense
    new_savings_rate = (
        new_monthly_savings / new_monthly_income * 100.0 if new_monthly_income > 0 else 0.0
    )
    new_runway_months = (
        starting_balance / max(new_monthly_expense, 1e-3) if new_monthly_expense > 5 else None
    )

    income_delta_total = (new_monthly_income - base_monthly_income) * horizon_factor
    expense_delta_total = (new_monthly_expense - base_monthly_expense) * horizon_factor
    net_delta = new_balance - base_balance

    warnings: List[str] = []
    if new_monthly_expense > base_monthly_income and new_balance < starting_balance * 0.5:
        warnings.append(
            "Your projected balance drops sharply. Consider reducing discretionary expenses."
        )
    if new_runway_months is not None and new_runway_months < 3:
        warnings.append(
            "Projected runway falls below 3 months. Review your savings plan."
        )
    if income_pct > 50:
        warnings.append("An income increase above 50% is unusually high — review the inputs.")

    explanation_lines: List[str] = [
        f"Starting balance: ₹{starting_balance:,.0f}.",
        f"Baseline projection (no changes): balance ≈ ₹{base_balance:,.0f}, surplus ≈ ₹{base['expected_savings']:,.0f}.",
        f"With your changes: income shift {income_pct:+.0f}%, expense shift {expense_pct:+.0f}%.",
        f"Projected ending balance: ₹{new_balance:,.0f} (Δ ₹{net_delta:,.0f}).",
    ]
    if new_savings_rate > 0:
        explanation_lines.append(
            f"New savings rate: {new_savings_rate:.1f}% (was {base_savings_rate:.1f}%)."
        )
    elif base_savings_rate > 0:
        explanation_lines.append(
            f"Savings rate moves to {new_savings_rate:.1f}% (was {base_savings_rate:.1f}%)."
        )

    return {
        "base_balance": round(base_balance, 2),
        "new_balance": round(new_balance, 2),
        "base_monthly_income": round(base_monthly_income, 2),
        "base_monthly_expense": round(base_monthly_expense, 2),
        "new_monthly_income": round(new_monthly_income, 2),
        "new_monthly_expense": round(new_monthly_expense, 2),
        "base_savings_rate": round(base_savings_rate, 1),
        "new_savings_rate": round(new_savings_rate, 1),
        "base_runway_months": (
            round(base_runway_months, 1) if base_runway_months is not None else None
        ),
        "new_runway_months": (
            round(new_runway_months, 1) if new_runway_months is not None else None
        ),
        "income_delta": round(income_delta_total * horizon_factor, 2),
        "expense_delta": round(expense_delta_total * horizon_factor, 2),
        "net_delta": round(net_delta, 2),
        "explanation": " ".join(explanation_lines),
        "warnings": warnings,
        "horizon_days": horizon_days,
    }
