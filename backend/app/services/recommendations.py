"""Recommendation generator — turns actual data findings into actionable text."""
from __future__ import annotations

from collections import defaultdict
from typing import Dict, List

from sqlalchemy.orm import Session

from app.models import Transaction


def generate_recommendations(db: Session, user_id: int, period_months: int = 6) -> List[Dict]:
    """Return a list of recommendations derived from real data."""
    from datetime import date, timedelta

    today = date.today()
    start = today - timedelta(days=period_months * 30)
    tx = (
        db.query(Transaction)
        .filter(Transaction.user_id == user_id, Transaction.transaction_date >= start)
        .all()
    )
    if not tx:
        return []

    monthly_expenses: Dict[str, float] = defaultdict(float)
    monthly_income: Dict[str, float] = defaultdict(float)
    for t in tx:
        m = f"{t.transaction_date.year:04d}-{t.transaction_date.month:02d}"
        if t.transaction_type == "expense":
            monthly_expenses[m] += t.amount
        else:
            monthly_income[m] += t.amount
    months = sorted(set(monthly_expenses) | set(monthly_income))
    if not months:
        return []

    # Category growth (last 3 months vs prior)
    cat_monthly: Dict[str, Dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for t in tx:
        if t.transaction_type == "expense" and t.category:
            cat_monthly[t.category][f"{t.transaction_date.year:04d}-{t.transaction_date.month:02d}"] += t.amount

    recs: List[Dict] = []

    # 1) Categories growing fastest vs previous 3 months
    last_n = months[-3:] if len(months) >= 3 else months
    prev_n = months[:-3] if len(months) >= 6 else months[:-1]
    growth = []
    for cat, by_month in cat_monthly.items():
        cur = sum(by_month.get(m, 0.0) for m in last_n)
        prev = sum(by_month.get(m, 0.0) for m in prev_n)
        if prev > 0:
            pct = (cur - prev) / prev * 100.0
            if cur > 0 and pct >= 15:
                growth.append((cat, pct, cur, prev))
    growth.sort(key=lambda x: -x[1])
    for cat, pct, cur, prev in growth[:2]:
        # Suggest a 15% reduction
        target_reduction = cur * 0.15
        recs.append({
            "category": cat,
            "title": f"{cat} expenses increased {pct:.0f}%",
            "explanation": (
                f"{cat} spending grew from ₹{prev:,.0f} to ₹{cur:,.0f} in the recent period. "
                f"Reducing this category by ~₹{target_reduction:,.0f}/month would lower the "
                f"{pct:.0f}% growth and stabilise your monthly surplus."
            ),
            "impact_estimate": round(target_reduction * 3, 2),
            "priority": "high" if pct >= 50 else "medium",
        })

    # 2) Savings rate improvement
    avg_inc = sum(monthly_income.values()) / max(1, len(monthly_income))
    avg_exp = sum(monthly_expenses.values()) / max(1, len(monthly_expenses))
    if avg_inc > 0 and avg_exp / avg_inc > 0.85:
        needed_cut = (avg_exp - 0.8 * avg_inc) / 3  # to reach 20% savings
        recs.append({
            "category": "Savings Rate",
            "title": "Push savings rate toward 20%",
            "explanation": (
                f"You're currently spending {avg_exp / avg_inc * 100:.0f}% of your income. "
                f"Cutting discretionary expenses by ~₹{needed_cut:,.0f}/month gets you to a 20% savings rate."
            ),
            "impact_estimate": round(needed_cut * 3, 2),
            "priority": "medium",
        })

    # 3) High-fee / bank charges
    bank_fees = sum(t.amount for t in tx if t.category == "Bank Charges" and t.transaction_type == "expense")
    if bank_fees > avg_inc * 0.005 and bank_fees > 50:
        recs.append({
            "category": "Bank Charges",
            "title": "Negotiate or reduce bank fees",
            "explanation": (
                f"Bank charges in this period total ₹{bank_fees:,.0f}. "
                "Switching to a lower-fee account or avoiding non-essential charges can save "
                f"~₹{bank_fees * 0.5:,.0f}/period."
            ),
            "impact_estimate": round(bank_fees * 0.5, 2),
            "priority": "low",
        })

    # 4) Subscription audit
    subs = [
        t for t in tx
        if t.transaction_type == "expense"
        and t.category in {"Subscriptions", "Entertainment"}
        and t.amount > 0
    ]
    if subs:
        sub_total = sum(t.amount for t in subs)
        if sub_total > avg_inc * 0.05:
            recs.append({
                "category": "Subscriptions",
                "title": "Audit active subscriptions",
                "explanation": (
                    f"You currently spend ~₹{sub_total:,.0f} across subscriptions/entertainment services. "
                    "Reviewing usage and cancelling unused services can save an estimated "
                    f"₹{sub_total * 0.2:,.0f}/month."
                ),
                "impact_estimate": round(sub_total * 0.2, 2),
                "priority": "low",
            })

    # 5) Emergency fund / liquidity
    from app.models import Account
    balance = sum((a.current_balance or 0.0) for a in db.query(Account).filter(Account.user_id == user_id).all())
    if avg_exp > 0 and balance < avg_exp * 2:
        recs.append({
            "category": "Liquidity",
            "title": "Build emergency buffer",
            "explanation": (
                f"Liquid balance ₹{balance:,.0f} covers less than 2 months of expenses. "
                f"Target 3–6 months (~₹{avg_exp * 3:,.0f} – ₹{avg_exp * 6:,.0f}) for resilience."
            ),
            "impact_estimate": round(avg_exp * 3 - balance, 2),
            "priority": "high",
        })

    # 6) Income diversification
    income_categories = set()
    for t in tx:
        if t.transaction_type == "income" and t.category:
            income_categories.add(t.category)
    if len(income_categories) <= 1 and sum(monthly_income.values()) > 0:
        recs.append({
            "category": "Income",
            "title": "Diversify income sources",
            "explanation": (
                "Your income is concentrated in a single category. "
                "Consider adding a side-income source (e.g., freelancing, investments) "
                "to reduce the impact of income shocks."
            ),
            "impact_estimate": round(avg_inc * 0.15 * 3, 2),
            "priority": "medium",
        })

    return recs
