"""Anomaly endpoints."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Anomaly, Transaction, User
from app.services.anomaly_detection import detect_anomalies, persist_anomalies

router = APIRouter(prefix="/anomalies", tags=["anomalies"])


@router.get("", summary="Detect anomalies (run on demand and return recent ones).")
def list_or_run(
    run: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if run:
        rows = detect_anomalies(db, user.id, limit=limit)
        rows = persist_anomalies(db, user.id, rows)
        # Hydrate with transaction details
        tx_lookup = {t.id: t for t in db.query(Transaction).filter(Transaction.user_id == user.id).all()}
        out = []
        for entry in rows:
            t = tx_lookup.get(entry["transaction_id"])
            if not t:
                continue
            out.append({
                "id": entry["id"],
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
                "detected_at": entry["detected_at"],
            })
        return {"items": out, "total": len(out)}

    rows = db.query(Anomaly).filter(Anomaly.user_id == user.id).order_by(Anomaly.detected_at.desc()).limit(limit).all()
    items = []
    tx_ids = [a.transaction_id for a in rows]
    tx_lookup = {t.id: t for t in db.query(Transaction).filter(Transaction.id.in_(tx_ids)).all()} if tx_ids else {}
    for a in rows:
        t = tx_lookup.get(a.transaction_id)
        items.append({
            "id": a.id,
            "transaction_id": a.transaction_id,
            "severity": a.severity,
            "anomaly_score": a.anomaly_score,
            "method": a.method,
            "reason": a.reason,
            "expected_value": a.expected_value,
            "actual_value": a.actual_value,
            "deviation_factor": a.deviation_factor,
            "transaction_date": a.transaction_date,
            "is_reviewed": a.is_reviewed,
            "transaction": (
                {
                    "id": t.id,
                    "amount": t.amount,
                    "description": t.description,
                    "merchant": t.merchant,
                    "category": t.category,
                    "transaction_date": t.transaction_date.isoformat(),
                    "transaction_type": t.transaction_type,
                    "currency": t.currency,
                } if t else None
            ),
            "detected_at": a.detected_at,
        })
    return {"items": items, "total": len(items)}


@router.post("/{anomaly_id}/review", summary="Mark an anomaly as reviewed.")
def mark_reviewed(anomaly_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = db.query(Anomaly).filter(Anomaly.id == anomaly_id, Anomaly.user_id == user.id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Anomaly not found.")
    a.is_reviewed = 1
    db.commit()
    return {"id": a.id, "is_reviewed": a.is_reviewed}
