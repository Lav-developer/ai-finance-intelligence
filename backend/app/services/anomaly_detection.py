"""Anomaly detection service (statistical)."""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta
from statistics import mean, pstdev
from typing import Dict, List, Optional, Set, Tuple

from sqlalchemy.orm import Session

from app.models import Anomaly, Transaction


def detect_anomalies(db: Session, user_id: int, *, limit: int = 200) -> List[Dict]:
    tx = (
        db.query(Transaction)
        .filter(Transaction.user_id == user_id)
        .order_by(Transaction.transaction_date.asc())
        .all()
    )
    if not tx:
        return []

    by_cat: Dict[str, List[Transaction]] = defaultdict(list)
    for t in tx:
        if t.transaction_type == "expense":
            by_cat[t.category or "Uncategorized"].append(t)

    anomalies: List[Dict] = []
    seen_ids: Set[int] = set()

    # 1) Per-category Z-score
    for cat, rows in by_cat.items():
        if len(rows) < 5:
            continue
        amounts = [r.amount for r in rows]
        mu = mean(amounts)
        sd = pstdev(amounts) if len(amounts) > 1 else 0.0
        if sd <= 0:
            continue
        for r in rows:
            z = (r.amount - mu) / sd
            if z >= 2.5:
                anomalies.append(
                    {
                        "transaction_id": r.id,
                        "severity": "high" if z >= 4.0 else "medium" if z >= 3.0 else "low",
                        "anomaly_score": min(1.0, round(z / 5.0, 3)),
                        "method": "zscore",
                        "reason": (
                            f"{cat} transaction ₹{r.amount:.0f} is {z:.2f}σ above your"
                            f" category average of ₹{mu:.0f}."
                        ),
                        "expected_value": round(mu, 2),
                        "actual_value": round(float(r.amount), 2),
                        "deviation_factor": round(float(r.amount) / max(1e-6, mu), 2),
                        "transaction_date": r.transaction_date,
                    }
                )
                seen_ids.add(r.id)

    # 2) IQR / upper-tail within category
    for cat, rows in by_cat.items():
        if len(rows) < 4:
            continue
        amounts = sorted(r.amount for r in rows)
        q1 = amounts[len(amounts) // 4]
        q3 = amounts[(3 * len(amounts)) // 4]
        iqr = q3 - q1
        upper_fence = q3 + 1.5 * iqr
        if upper_fence <= 0:
            continue
        for r in rows:
            if r.id in seen_ids:
                continue
            if r.amount > upper_fence and r.amount > q1 * 2:
                factor = r.amount / max(1.0, q3)
                anomalies.append(
                    {
                        "transaction_id": r.id,
                        "severity": "high" if factor >= 2.5 else "medium",
                        "anomaly_score": min(
                            1.0,
                            round(min(1.0, (r.amount - upper_fence) / max(upper_fence, 1.0)), 3),
                        ),
                        "method": "iqr",
                        "reason": (
                            f"{cat} transaction ₹{r.amount:.0f} is {factor:.1f}× the typical"
                            " upper-bound for this category."
                        ),
                        "expected_value": round(float(q3), 2),
                        "actual_value": round(float(r.amount), 2),
                        "deviation_factor": round(factor, 2),
                        "transaction_date": r.transaction_date,
                    }
                )
                seen_ids.add(r.id)

    # 3) Duplicate detection (same merchant + amount within 7 days)
    by_merchant: Dict[Tuple[str, float], List[Transaction]] = defaultdict(list)
    for t in tx:
        key = ((t.merchant or t.description[:30]).lower(), round(t.amount, 2))
        by_merchant[key].append(t)
    for (merchant, amount), rows in by_merchant.items():
        if merchant == "" or amount < 1 or len(rows) < 2:
            continue
        rows.sort(key=lambda r: r.transaction_date)
        for i in range(len(rows) - 1):
            a, b = rows[i], rows[i + 1]
            if abs((b.transaction_date - a.transaction_date).days) <= 7:
                if a.id not in seen_ids:
                    anomalies.append(
                        {
                            "transaction_id": a.id,
                            "severity": "low",
                            "anomaly_score": 0.55,
                            "method": "duplicate",
                            "reason": (
                                f"A very similar {merchant or 'transaction'} of ₹{amount:.0f}"
                                f" appeared within {abs((b.transaction_date - a.transaction_date).days)} day(s)."
                            ),
                            "expected_value": round(float(amount), 2),
                            "actual_value": round(float(amount), 2),
                            "deviation_factor": 1.0,
                            "transaction_date": a.transaction_date,
                        }
                    )
                    seen_ids.add(a.id)

    # 4) Sudden category spike (last 30 days vs prior 60 days)
    today = date.today()
    last30 = today - timedelta(days=30)
    prior90 = today - timedelta(days=90)
    for cat, rows in by_cat.items():
        recent = [r.amount for r in rows if r.transaction_date >= last30]
        prior = [r.amount for r in rows if prior90 <= r.transaction_date < last30]
        if len(recent) < 3 or len(prior) < 3:
            continue
        mu_recent = mean(recent)
        mu_prior = mean(prior)
        if mu_prior <= 0:
            continue
        if mu_recent / mu_prior >= 2.5:
            for r in rows:
                if r.transaction_date < last30 or r.id in seen_ids:
                    continue
                anomalies.append(
                    {
                        "transaction_id": r.id,
                        "severity": "medium",
                        "anomaly_score": min(1.0, round(mu_recent / mu_prior / 5.0, 3)),
                        "method": "category_spike",
                        "reason": (
                            f"{cat} spending is {mu_recent / mu_prior:.1f}× higher in the last"
                            " 30 days compared to the prior 60 days."
                        ),
                        "expected_value": round(mu_prior, 2),
                        "actual_value": round(mu_recent, 2),
                        "deviation_factor": round(mu_recent / mu_prior, 2),
                        "transaction_date": r.transaction_date,
                    }
                )
                seen_ids.add(r.id)

    anomalies.sort(key=lambda a: (a["anomaly_score"], a["transaction_date"]), reverse=True)
    anomalies = anomalies[:limit]

    out: List[Dict] = []
    tx_lookup = {t.id: t for t in tx}
    for entry in anomalies:
        t = tx_lookup.get(entry["transaction_id"])
        if not t:
            continue
        out.append(
            {
                "id": None,
                "transaction_id": t.id,
                "severity": entry["severity"],
                "anomaly_score": entry["anomaly_score"],
                "method": entry["method"],
                "reason": entry["reason"],
                "expected_value": entry["expected_value"],
                "actual_value": entry["actual_value"],
                "deviation_factor": entry["deviation_factor"],
                "transaction_date": t.transaction_date,
                "is_reviewed": 0,
                "transaction": {
                    "id": t.id,
                    "amount": t.amount,
                    "description": t.description,
                    "merchant": t.merchant,
                    "category": t.category,
                    "transaction_date": t.transaction_date.isoformat(),
                    "transaction_type": t.transaction_type,
                    "currency": t.currency,
                },
                "detected_at": datetime.utcnow(),
            }
        )
    return out


def persist_anomalies(db: Session, user_id: int, anomalies: List[Dict]) -> List[Dict]:
    db.query(Anomaly).filter(Anomaly.user_id == user_id).delete()
    out: List[Dict] = []
    for entry in anomalies:
        a = Anomaly(
            user_id=user_id,
            transaction_id=entry["transaction_id"],
            severity=entry["severity"],
            anomaly_score=entry["anomaly_score"],
            method=entry["method"],
            reason=entry["reason"],
            expected_value=entry["expected_value"],
            actual_value=entry["actual_value"],
            deviation_factor=entry["deviation_factor"],
            detected_at=datetime.utcnow(),
            transaction_date=entry["transaction_date"],
            is_reviewed=0,
        )
        db.add(a)
        db.flush()
        entry["id"] = a.id
        out.append(entry)
    db.commit()
    return out
    db.commit()
    return out
