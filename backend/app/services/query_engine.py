"""Structured query engine for the AI financial assistant.

It maps natural-language questions to deterministic SQL/aggregations and
returns a structured answer.  The LLM call (if configured) is purely for
natural language explanation on top of the structured result.
"""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Account, Transaction

# ---------- intent classifiers -----------------------------------------------
INTENT_KEYWORDS = {
    "top_categories": ["top categor", "biggest expense", "highest categor", "largest categor", "top spending"],
    "category_total": [
        "spent on", "spend on", "spending on", "cost of", "how much on",
        "total on", "amount on", "how much did i spend", "spend.*category",
    ],
    "merchant_total": [
        "spent at", "spend at", "transactions? at", "total at", "amount at", "from .*",
    ],
    "expense_change": [
        "why did my expense", "expense increase", "expenses increase", "expense went up",
        "expenses went up", "expense change", "expense .* last month",
        "this month vs", "increased this month",
    ],
    "savings_compare": [
        "saving more", "saving less", "am i saving", "compare savings",
        "month over month savings", "savings change",
    ],
    "cash_runway": ["runway", "how long will", "how many months", "months of savings"],
    "forecast_expense": ["what if .* expense", "if expenses increase", "10% more", "15% more"],
    "forecast_income": ["what if .* income", "if income increase", "10% higher income"],
    "totals_window": [
        "total income", "total expense", "income last", "expenses last",
        "spending in", "income in", "spending during", "income during",
    ],
    "balance": ["current balance", "how much do i have", "what is my balance", "my balance"],
    "category_growth": [
        "growing fastest", "grow fastest", "rising fastest", "increasing most",
        "categories .* grow",
    ],
    "largest_transactions": [
        "biggest transaction", "largest transaction", "top transactions", "largest payments",
    ],
    "merchant_list": ["most frequent merchant", "where do i", "frequent merchants", "merchant list"],
    "recurring": ["recurring", "subscriptions", "monthly payments"],
}


def _detect_intent(text: str) -> str:
    t = text.lower().strip()
    for intent, keywords in INTENT_KEYWORDS.items():
        for kw in keywords:
            pattern_kw = kw.replace("*", r"\w*")
            pattern = r"\b" + re.escape(pattern_kw) + r"\b"
            if re.search(pattern, t) or kw in t:
                return intent
    # Fallback heuristic: if a number + time phrase → totals_window
    if re.search(r"\d+\s*(day|week|month|year)", t):
        return "totals_window"
    return "general"


def _parse_window(text: str) -> Tuple[Optional[date], Optional[date]]:
    t = text.lower()
    today = date.today()
    m = re.search(r"last\s+(\d+)\s*(day|week|month|year)", t)
    if m:
        n = int(m.group(1))
        unit = m.group(2)
        if unit == "day":
            return today - timedelta(days=n - 1), today
        if unit == "week":
            return today - timedelta(weeks=n) + timedelta(days=1), today
        if unit == "month":
            return today - timedelta(days=n * 30) + timedelta(days=1), today
        if unit == "year":
            return today - timedelta(days=n * 365) + timedelta(days=1), today
    if "this month" in t:
        return today.replace(day=1), today
    if "last month" in t:
        first_this = today.replace(day=1)
        last_prev = first_this - timedelta(days=1)
        first_prev = last_prev.replace(day=1)
        return first_prev, last_prev
    if "this year" in t:
        return today.replace(month=1, day=1), today
    if "last year" in t:
        last_year = today.year - 1
        return date(last_year, 1, 1), date(last_year, 12, 31)
    if "today" in t:
        return today, today
    if "yesterday" in t:
        y = today - timedelta(days=1)
        return y, y
    # default: 90 days
    return today - timedelta(days=89), today


def _extract_amount_pct(text: str) -> float:
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", text)
    return float(m.group(1)) if m else 0.0


def _find_category_name(text: str, available: List[str]) -> Optional[str]:
    t = " " + text.lower() + " "
    for name in sorted(available, key=lambda x: -len(x)):
        if f" {name.lower()} " in t or name.lower() in t:
            return name
    # partial match
    for name in available:
        if name.lower().split()[0] in t:
            return name
    return None


def _find_merchant(text: str, available: List[str]) -> Optional[str]:
    t = " " + text.lower() + " "
    for name in sorted(available, key=lambda x: -len(x)):
        if name and (f" {name.lower()} " in t or name.lower() in t):
            return name
    return None


# ---------- public API --------------------------------------------------------
def answer_question(db: Session, user_id: int, question: str) -> Dict[str, Any]:
    """Return a structured answer for ``question`` based on user data."""
    intent = _detect_intent(question)
    start, end = _parse_window(question)
    transactions = (
        db.query(Transaction).filter(Transaction.user_id == user_id).all()
    )
    if intent == "totals_window" or intent == "general":
        return _answer_totals_window(db, user_id, transactions, start, end, question)
    if intent == "top_categories":
        return _answer_top_categories(db, user_id, transactions, start, end)
    if intent == "category_total":
        return _answer_category_total(db, user_id, transactions, start, end, question)
    if intent == "merchant_total":
        return _answer_merchant_total(db, user_id, transactions, start, end, question)
    if intent == "expense_change":
        return _answer_expense_change(db, user_id, transactions, start, end)
    if intent == "savings_compare":
        return _answer_savings_compare(db, user_id, transactions, start, end)
    if intent == "cash_runway":
        return _answer_runway(db, user_id)
    if intent == "forecast_expense":
        return _answer_whatif(db, user_id, expense_pct=_extract_amount_pct(question), transactions=transactions)
    if intent == "forecast_income":
        return _answer_whatif(db, user_id, income_pct=_extract_amount_pct(question), transactions=transactions)
    if intent == "balance":
        return _answer_balance(db, user_id)
    if intent == "category_growth":
        return _answer_category_growth(db, user_id, transactions, start, end)
    if intent == "largest_transactions":
        return _answer_largest(db, user_id, transactions, start, end)
    if intent == "merchant_list":
        return _answer_merchant_list(db, user_id, transactions, start, end)
    if intent == "recurring":
        return _answer_recurring(db, user_id, transactions, start, end)
    return _answer_totals_window(db, user_id, transactions, start, end, question)


def _answer_totals_window(db: Session, user_id: int, tx: List[Transaction], start: Optional[date], end: Optional[date], question: str) -> Dict:
    in_window = [t for t in tx if (not start or t.transaction_date >= start) and (not end or t.transaction_date <= end)]
    income = sum(t.amount for t in in_window if t.transaction_type == "income")
    expenses = sum(t.amount for t in in_window if t.transaction_type == "expense")
    savings = income - expenses
    return {
        "intent": "totals_window",
        "structured": {
            "window_start": start.isoformat() if start else None,
            "window_end": end.isoformat() if end else None,
            "income": round(income, 2),
            "expenses": round(expenses, 2),
            "savings": round(savings, 2),
            "savings_rate": round(savings / income * 100.0, 1) if income > 0 else 0.0,
            "tx_count": len(in_window),
        },
        "answer": (
            f"Between {start} and {end}, your income was ₹{income:,.0f} and expenses were ₹{expenses:,.0f}, "
            f"for a net savings of ₹{savings:,.0f} (savings rate "
            f"{('%.1f' % (savings / income * 100.0)) if income > 0 else '0.0'}%) across {len(in_window)} transactions."
        ),
        "citations": [
            {"type": "metric", "label": "Window totals", "detail": f"{start} → {end}", "value": {"income": income, "expenses": expenses}}
        ],
    }


def _answer_top_categories(db: Session, user_id: int, tx: List[Transaction], start: Optional[date], end: Optional[date]) -> Dict:
    by_cat: Dict[str, float] = defaultdict(float)
    for t in tx:
        if t.transaction_type != "expense":
            continue
        if start and t.transaction_date < start:
            continue
        if end and t.transaction_date > end:
            continue
        if not t.category:
            continue
        by_cat[t.category] += t.amount
    top = sorted(by_cat.items(), key=lambda kv: -kv[1])[:5]
    total = sum(by_cat.values())
    parts = [f"{cat} ₹{amt:,.0f} ({amt / total * 100.0 if total > 0 else 0:.1f}%)" for cat, amt in top]
    return {
        "intent": "top_categories",
        "structured": {
            "categories": [
                {"category": c, "total": round(a, 2), "percentage": round(a / total * 100.0, 1) if total > 0 else 0.0}
                for c, a in top
            ],
            "total_expense": round(total, 2),
        },
        "answer": f"Your top expense categories are: {', '.join(parts)}." if parts else "No expenses in this window.",
        "citations": [{"type": "category", "label": cat, "detail": f"₹{amt:,.0f}"} for cat, amt in top],
    }


def _answer_category_total(db: Session, user_id: int, tx: List[Transaction], start: Optional[date], end: Optional[date], question: str) -> Dict:
    available_cats = sorted({t.category for t in tx if t.category}, key=lambda x: -len(x))
    cat = _find_category_name(question, available_cats)
    if not cat:
        return {"intent": "category_total", "structured": {"matched": None}, "answer": "I couldn't identify a category in your question. Try: 'How much did I spend on Food & Dining?'", "citations": []}
    in_window = [t for t in tx if t.category == cat and t.transaction_type == "expense" and (not start or t.transaction_date >= start) and (not end or t.transaction_date <= end)]
    total = sum(t.amount for t in in_window)
    by_merchant: Dict[str, float] = defaultdict(float)
    for t in in_window:
        if t.merchant:
            by_merchant[t.merchant] += t.amount
    top_merchants = sorted(by_merchant.items(), key=lambda kv: -kv[1])[:3]
    ms = ", ".join(f"{m} ₹{a:,.0f}" for m, a in top_merchants) if top_merchants else "no merchant breakdown"
    return {
        "intent": "category_total",
        "structured": {
            "matched_category": cat,
            "total": round(total, 2),
            "tx_count": len(in_window),
            "top_merchants": [{"merchant": m, "total": round(a, 2)} for m, a in top_merchants],
        },
        "answer": f"You spent ₹{total:,.0f} on {cat} between {start} and {end} across {len(in_window)} transactions. Top merchants: {ms}.",
        "citations": [
            {"type": "category", "label": cat, "detail": f"₹{total:,.0f}"},
            *[{"type": "transaction", "label": m, "detail": f"₹{a:,.0f}"} for m, a in top_merchants],
        ],
    }


def _answer_merchant_total(db: Session, user_id: int, tx: List[Transaction], start: Optional[date], end: Optional[date], question: str) -> Dict:
    available_merchants = sorted({t.merchant for t in tx if t.merchant}, key=lambda x: -len(x))
    merchant = _find_merchant(question, available_merchants)
    if not merchant:
        return {"intent": "merchant_total", "structured": {"matched": None}, "answer": "I couldn't identify a merchant in your question. Try: 'How much did I spend at Amazon?'", "citations": []}
    in_window = [
        t for t in tx
        if (t.merchant == merchant or merchant.lower() in (t.description or "").lower())
        and t.transaction_type == "expense"
        and (not start or t.transaction_date >= start)
        and (not end or t.transaction_date <= end)
    ]
    total = sum(t.amount for t in in_window)
    by_cat: Dict[str, float] = defaultdict(float)
    for t in in_window:
        if t.category:
            by_cat[t.category] += t.amount
    top_cat = sorted(by_cat.items(), key=lambda kv: -kv[1])[:3]
    cs = ", ".join(f"{c} ₹{a:,.0f}" for c, a in top_cat) if top_cat else "no category breakdown"
    return {
        "intent": "merchant_total",
        "structured": {
            "matched_merchant": merchant,
            "total": round(total, 2),
            "tx_count": len(in_window),
            "by_category": [{"category": c, "total": round(a, 2)} for c, a in top_cat],
        },
        "answer": f"You spent ₹{total:,.0f} at {merchant} between {start} and {end} across {len(in_window)} transactions. Top categories: {cs}.",
        "citations": [
            {"type": "merchant", "label": merchant, "detail": f"₹{total:,.0f}"},
            *[{"type": "category", "label": c, "detail": f"₹{a:,.0f}"} for c, a in top_cat],
        ],
    }


def _answer_expense_change(db: Session, user_id: int, tx: List[Transaction], start: Optional[date], end: Optional[date]) -> Dict:
    today = date.today()
    cur_start = start or (today - timedelta(days=29))
    cur_end = end or today
    days = (cur_end - cur_start).days + 1
    prev_end = cur_start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=days - 1)

    def total(s, e, kind):
        return sum(t.amount for t in tx if t.transaction_type == kind and s <= t.transaction_date <= e)

    cur_e = total(cur_start, cur_end, "expense")
    cur_i = total(cur_start, cur_end, "income")
    prv_e = total(prev_start, prev_end, "expense")
    prv_i = total(prev_start, prev_end, "income")
    diff = cur_e - prv_e
    pct = (diff / prv_e * 100.0) if prv_e > 0 else (100.0 if cur_e > 0 else 0.0)

    # biggest movers by category
    def cat_sum(s, e):
        out: Dict[str, float] = defaultdict(float)
        for t in tx:
            if t.transaction_type == "expense" and t.category and s <= t.transaction_date <= e:
                out[t.category] += t.amount
        return out

    a, b = cat_sum(cur_start, cur_end), cat_sum(prev_start, prev_end)
    movers = []
    for cat in set(list(a.keys()) + list(b.keys())):
        d = a.get(cat, 0.0) - b.get(cat, 0.0)
        movers.append({"category": cat, "delta": round(d, 2), "current": round(a.get(cat, 0.0), 2), "previous": round(b.get(cat, 0.0), 2)})
    movers.sort(key=lambda x: -abs(x["delta"]))
    top = movers[:5]
    drivers = ", ".join(f"{m['category']} {'+' if m['delta'] > 0 else ''}₹{m['delta']:,.0f}" for m in top if abs(m["delta"]) > 0)

    return {
        "intent": "expense_change",
        "structured": {
            "current_window": {"income": round(cur_i, 2), "expenses": round(cur_e, 2)},
            "previous_window": {"income": round(prv_i, 2), "expenses": round(prv_e, 2)},
            "expense_diff": round(diff, 2),
            "expense_diff_pct": round(pct, 1),
            "drivers": top,
        },
        "answer": (
            f"Between {cur_start} and {cur_end} your expenses were ₹{cur_e:,.0f} "
            f"({'+' if diff > 0 else ''}₹{diff:,.0f} / {'+' if pct > 0 else ''}{pct:.1f}% vs the prior period). "
            f"Top drivers: {drivers or 'no major movers'}."
        ),
        "citations": [{"type": "category", "label": d["category"], "detail": f"Δ ₹{d['delta']:,.0f}"} for d in top],
    }


def _answer_savings_compare(db: Session, user_id: int, tx: List[Transaction], start: Optional[date], end: Optional[date]) -> Dict:
    today = date.today()
    cur_start = start or (today - timedelta(days=29))
    cur_end = end or today
    days = (cur_end - cur_start).days + 1
    prev_end = cur_start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=days - 1)

    def flows(s, e):
        i = sum(t.amount for t in tx if t.transaction_type == "income" and s <= t.transaction_date <= e)
        e_amt = sum(t.amount for t in tx if t.transaction_type == "expense" and s <= t.transaction_date <= e)
        return i, e_amt

    cur_i, cur_e = flows(cur_start, cur_end)
    prv_i, prv_e = flows(prev_start, prev_end)
    cur_savings = cur_i - cur_e
    prv_savings = prv_i - prv_e
    cur_rate = cur_savings / cur_i * 100.0 if cur_i > 0 else 0.0
    prv_rate = prv_savings / prv_i * 100.0 if prv_i > 0 else 0.0
    if cur_savings > prv_savings:
        verdict = "Yes — you saved more this period."
    elif cur_savings < prv_savings:
        verdict = "No — you saved less this period."
    else:
        verdict = "Your savings are equal to the previous period."
    return {
        "intent": "savings_compare",
        "structured": {
            "current": {"income": round(cur_i, 2), "expenses": round(cur_e, 2), "savings": round(cur_savings, 2), "savings_rate": round(cur_rate, 1)},
            "previous": {"income": round(prv_i, 2), "expenses": round(prv_e, 2), "savings": round(prv_savings, 2), "savings_rate": round(prv_rate, 1)},
        },
        "answer": f"{verdict} Current savings ₹{cur_savings:,.0f} ({cur_rate:.1f}% rate); previous ₹{prv_savings:,.0f} ({prv_rate:.1f}%).",
        "citations": [{"type": "metric", "label": "Savings comparison", "detail": f"Δ ₹{cur_savings - prv_savings:,.0f}"}],
    }


def _answer_runway(db: Session, user_id: int) -> Dict:
    accounts = db.query(Account).filter(Account.user_id == user_id).all()
    balance = sum((a.current_balance or 0.0) for a in accounts)
    tx = db.query(Transaction).filter(Transaction.user_id == user_id).all()
    if not tx:
        return {"intent": "cash_runway", "structured": {"balance": balance}, "answer": "No transactions yet — can't estimate runway.", "citations": []}
    monthly: Dict[str, float] = defaultdict(float)
    for t in tx:
        if t.transaction_type == "expense":
            m = f"{t.transaction_date.year:04d}-{t.transaction_date.month:02d}"
            monthly[m] += t.amount
    months = max(1, len(monthly))
    avg_burn = sum(monthly.values()) / months
    runway = balance / avg_burn if avg_burn > 5 else None
    rate_text = f"{runway:.1f} months at ₹{avg_burn:,.0f}/month" if runway is not None else "Income covers expenses indefinitely"
    return {
        "intent": "cash_runway",
        "structured": {
            "balance": round(balance, 2),
            "avg_monthly_burn": round(avg_burn, 2),
            "runway_months": None if runway is None else round(runway, 2),
        },
        "answer": f"Current liquid balance ₹{balance:,.0f}; average monthly expenses ₹{avg_burn:,.0f}. Estimated runway: {rate_text}.",
        "citations": [{"type": "metric", "label": "Cash runway", "detail": rate_text}],
    }


def _answer_whatif(db: Session, user_id: int, *, transactions: List[Transaction], expense_pct: float = 0.0, income_pct: float = 0.0) -> Dict:
    monthly: Dict[str, Dict[str, float]] = defaultdict(lambda: {"income": 0.0, "expense": 0.0})
    for t in transactions:
        if t.transaction_type in ("income", "expense"):
            m = f"{t.transaction_date.year:04d}-{t.transaction_date.month:02d}"
            monthly[m][t.transaction_type] += t.amount
    months = max(1, len(monthly))
    avg_i = sum(m["income"] for m in monthly.values()) / months
    avg_e = sum(m["expense"] for m in monthly.values()) / months
    new_i = avg_i * (1 + income_pct / 100.0)
    new_e = avg_e * (1 + expense_pct / 100.0)
    accounts = db.query(Account).filter(Account.user_id == user_id).all()
    balance = sum((a.current_balance or 0.0) for a in accounts)
    horizon = 90
    new_balance = balance + (new_i - new_e) * (horizon / 30.0)
    base_balance = balance + (avg_i - avg_e) * (horizon / 30.0)
    return {
        "intent": "forecast",
        "structured": {
            "baseline_monthly_income": round(avg_i, 2),
            "baseline_monthly_expense": round(avg_e, 2),
            "new_monthly_income": round(new_i, 2),
            "new_monthly_expense": round(new_e, 2),
            "horizon_days": horizon,
            "baseline_horizon_balance": round(base_balance, 2),
            "scenario_horizon_balance": round(new_balance, 2),
            "delta": round(new_balance - base_balance, 2),
            "delta_pct": round((new_balance - base_balance) / max(1.0, base_balance) * 100.0, 1),
        },
        "answer": (
            f"If your income {'increases' if income_pct > 0 else 'decreases'} by {income_pct:.0f}% and "
            f"your expenses {'increase' if expense_pct > 0 else 'decrease'} by {expense_pct:.0f}%, "
            f"your projected 90-day balance would move from ₹{base_balance:,.0f} to ₹{new_balance:,.0f} "
            f"(Δ ₹{new_balance - base_balance:,.0f})."
        ),
        "citations": [{"type": "scenario", "label": "What-if", "detail": f"Income {income_pct:+.0f}% / Expense {expense_pct:+.0f}%"}],
    }


def _answer_balance(db: Session, user_id: int) -> Dict:
    accounts = db.query(Account).filter(Account.user_id == user_id).all()
    balance = sum((a.current_balance or 0.0) for a in accounts)
    return {
        "intent": "balance",
        "structured": {"balance": round(balance, 2), "accounts": len(accounts)},
        "answer": f"Your current liquid balance across {len(accounts)} account(s) is ₹{balance:,.0f}.",
        "citations": [{"type": "metric", "label": "Current balance", "detail": f"₹{balance:,.0f}"}],
    }


def _answer_category_growth(db: Session, user_id: int, tx: List[Transaction], start: Optional[date], end: Optional[date]) -> Dict:
    cat_monthly: Dict[str, Dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for t in tx:
        if t.transaction_type == "expense" and t.category:
            cat_monthly[t.category][f"{t.transaction_date.year:04d}-{t.transaction_date.month:02d}"] += t.amount
    months = sorted(set(m for c in cat_monthly.values() for m in c))
    if len(months) < 2:
        return {"intent": "category_growth", "structured": {"available": months}, "answer": "Need at least two months to compute category growth.", "citations": []}
    half = max(1, len(months) // 2)
    prev, cur = months[:half], months[half:]
    growth = []
    for cat, by_month in cat_monthly.items():
        a = sum(by_month.get(m, 0.0) for m in prev)
        b = sum(by_month.get(m, 0.0) for m in cur)
        if a > 0 and b > 0:
            pct = (b - a) / a * 100.0
            if pct > 0:
                growth.append((cat, pct, b, a))
    growth.sort(key=lambda x: -x[1])
    top = growth[:5]
    parts = [f"{cat} {'+' if pct > 0 else ''}{pct:.0f}% (₹{a:,.0f} → ₹{b:,.0f})" for cat, pct, b, a in top]
    return {
        "intent": "category_growth",
        "structured": {
            "previous_months": prev,
            "current_months": cur,
            "growth": [
                {"category": c, "pct": round(p, 1), "current": round(b, 2), "previous": round(a, 2)}
                for c, p, b, a in top
            ],
        },
        "answer": f"Categories growing fastest recently: {', '.join(parts) if parts else 'no growth detected'}.",
        "citations": [{"type": "category", "label": c, "detail": f"+{p:.0f}%"} for c, p, _, _ in top],
    }


def _answer_largest(db: Session, user_id: int, tx: List[Transaction], start: Optional[date], end: Optional[date]) -> Dict:
    in_window = [
        t for t in tx
        if t.transaction_type == "expense"
        and (not start or t.transaction_date >= start)
        and (not end or t.transaction_date <= end)
    ]
    in_window.sort(key=lambda t: -t.amount)
    top = in_window[:5]
    parts = [f"₹{t.amount:,.0f} at {t.merchant or t.description[:30]} ({t.transaction_date})" for t in top]
    return {
        "intent": "largest_transactions",
        "structured": {
            "items": [
                {"amount": t.amount, "description": t.description, "merchant": t.merchant, "category": t.category, "transaction_date": t.transaction_date.isoformat()}
                for t in top
            ]
        },
        "answer": f"Your largest expenses between {start} and {end}: {', '.join(parts) if parts else 'no transactions'}.",
        "citations": [{"type": "transaction", "label": t.description, "detail": f"₹{t.amount:,.0f}"} for t in top],
    }


def _answer_merchant_list(db: Session, user_id: int, tx: List[Transaction], start: Optional[date], end: Optional[date]) -> Dict:
    by_merchant: Dict[str, Dict[str, float]] = defaultdict(lambda: {"total": 0.0, "count": 0})
    for t in tx:
        if t.transaction_type != "expense":
            continue
        if start and t.transaction_date < start:
            continue
        if end and t.transaction_date > end:
            continue
        if not t.merchant:
            continue
        by_merchant[t.merchant]["total"] += t.amount
        by_merchant[t.merchant]["count"] += 1
    out = sorted(by_merchant.items(), key=lambda kv: -kv[1]["count"])
    top = out[:5]
    parts = [f"{m} ({int(v['count'])} txns, ₹{v['total']:,.0f})" for m, v in top]
    return {
        "intent": "merchant_list",
        "structured": {
            "items": [{"merchant": m, "count": int(v["count"]), "total": round(v["total"], 2)} for m, v in top],
        },
        "answer": f"Most frequent merchants: {', '.join(parts) if parts else 'no merchant data yet'}.",
        "citations": [{"type": "merchant", "label": m, "detail": f"{int(v['count'])} txns"} for m, v in top],
    }


def _answer_recurring(db: Session, user_id: int, tx: List[Transaction], start: Optional[date], end: Optional[date]) -> Dict:
    by_merchant: Dict[str, List[Transaction]] = defaultdict(list)
    for t in tx:
        if t.transaction_type != "expense":
            continue
        if start and t.transaction_date < start:
            continue
        if end and t.transaction_date > end:
            continue
        if not t.merchant:
            continue
        by_merchant[t.merchant].append(t)
    recurring = []
    for m, lst in by_merchant.items():
        if len(lst) < 2:
            continue
        dates = sorted(t.transaction_date for t in lst)
        gaps = [(dates[i] - dates[i - 1]).days for i in range(1, len(dates))]
        if not gaps:
            continue
        avg_gap = sum(gaps) / len(gaps)
        if 20 <= avg_gap <= 40:
            avg_amt = sum(t.amount for t in lst) / len(lst)
            recurring.append({"merchant": m, "occurrences": len(lst), "avg_amount": round(avg_amt, 2), "cadence_days": round(avg_gap, 1)})
    recurring.sort(key=lambda x: -x["occurrences"])
    parts = [f"{r['merchant']} ₹{r['avg_amount']:,.0f}/month" for r in recurring[:5]]
    return {
        "intent": "recurring",
        "structured": {"items": recurring[:10]},
        "answer": f"Detected recurring expenses: {', '.join(parts) if parts else 'no recurring patterns found'}.",
        "citations": [{"type": "merchant", "label": r["merchant"], "detail": f"~{r['cadence_days']:.0f} day cadence"} for r in recurring[:5]],
    }


# ---------- RAG knowledge retrieval ------------------------------------------
KNOWLEDGE_BASE = [
    {
        "topic": "liquidity",
        "title": "Liquidity",
        "content": (
            "Liquidity measures how quickly your assets can be turned into cash without losing value. "
            "High liquidity means you have enough cash or near-cash (savings accounts, money-market funds) "
            "to cover short-term obligations. A common rule is to keep 3–6 months of essential expenses in "
            "easily accessible accounts."
        ),
    },
    {
        "topic": "savings_rate",
        "title": "Savings Rate",
        "content": (
            "Savings rate is the share of your income that you save = (income - expenses) / income. "
            "A common target is 20% (the 50/30/20 budget: 50% needs, 30% wants, 20% savings). The higher "
            "your savings rate, the faster your net worth grows through compounding."
        ),
    },
    {
        "topic": "cash_flow",
        "title": "Cash Flow",
        "content": (
            "Cash flow is the net movement of money in and out of your accounts over a period. "
            "Positive cash flow means income exceeds expenses; negative cash flow means the opposite. "
            "Tracking cash flow helps you spot overspending and plan for upcoming expenses."
        ),
    },
    {
        "topic": "burn_rate",
        "title": "Burn Rate",
        "content": (
            "Burn rate is the rate at which you spend money over a period (typically monthly). "
            "For businesses, burn rate determines runway — how long you can operate before running out "
            "of cash. Personal burn rate is your monthly expenses."
        ),
    },
    {
        "topic": "runway",
        "title": "Cash Runway",
        "content": (
            "Cash runway is how many months your current liquid balance can cover your average monthly "
            "expenses. Runway = current balance / monthly burn. A 3–6 month runway is a common safety target."
        ),
    },
    {
        "topic": "debt_to_income",
        "title": "Debt-to-Income Ratio",
        "content": (
            "Debt-to-income (DTI) ratio = monthly debt payments / gross monthly income. Lenders typically "
            "prefer DTI below 36%. Lower DTI means more flexibility, less financial stress, and easier "
            "qualification for new credit."
        ),
    },
    {
        "topic": "working_capital",
        "title": "Working Capital",
        "content": (
            "Working capital = current assets − current liabilities. It measures short-term financial "
            "health and operational liquidity. For small businesses, positive working capital means short-term "
            "obligations can be met without raising new financing."
        ),
    },
    {
        "topic": "financial_ratios",
        "title": "Financial Ratios",
        "content": (
            "Financial ratios quantify aspects of your finances. Useful personal ratios are: "
            "savings rate, debt-to-income ratio, expense ratio (expenses÷income), emergency fund ratio "
            "(liquid balance ÷ monthly expenses), and net worth ratio (assets ÷ liabilities)."
        ),
    },
    {
        "topic": "anomaly",
        "title": "Unusual Activity",
        "content": (
            "An 'anomaly' is a transaction that stands out from your typical spending pattern — larger "
            "than usual, in an unusual category, or unexpectedly frequent. Anomalies can be perfectly "
            "legitimate (a planned large purchase) but worth flagging. We avoid calling them fraud unless "
            "stronger evidence is available."
        ),
    },
    {
        "topic": "forecast",
        "title": "Forecasts",
        "content": (
            "Forecasts are model-based predictions of future cash flow using your historical transactions. "
            "They are analytical estimates, not guarantees. Uncertainty bounds widen the further ahead we "
            "look, because everyday life introduces variance."
        ),
    },
]


def fetch_knowledge(query: str, limit: int = 3) -> List[Dict]:
    q = query.lower()
    scored = []
    for entry in KNOWLEDGE_BASE:
        text = (entry["title"] + " " + entry["content"] + " " + entry["topic"]).lower()
        score = sum(1 for kw in q.split() if len(kw) > 3 and kw in text)
        score += 5 if entry["topic"] in q else 0
        scored.append((score, entry))
    scored.sort(key=lambda x: -x[0])
    return [e for s, e in scored[:limit] if s > 0]


def explain_concept(query: str) -> Dict:
    """Return the most relevant knowledge chunks for a financial concept question."""
    matches = fetch_knowledge(query)
    if not matches:
        return {
            "intent": "knowledge",
            "answer": "I don't have a stored explanation for that term yet. Try asking about liquidity, savings rate, runway, or burn rate.",
            "structured": {"matches": []},
            "citations": [],
        }
    parts = []
    for m in matches:
        parts.append(f"**{m['title']}** — {m['content']}")
    return {
        "intent": "knowledge",
        "structured": {"matches": [{"topic": m["topic"], "title": m["title"]} for m in matches]},
        "answer": "\n\n".join(parts),
        "citations": [{"type": "knowledge", "label": m["title"], "detail": m["topic"]} for m in matches],
    }
