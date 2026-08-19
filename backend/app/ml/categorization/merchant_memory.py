"""Builds a per-user merchant→category map from stored TransactionFeedback rows."""
from __future__ import annotations

from collections import Counter
from typing import Dict

from sqlalchemy.orm import Session

from app.ml.categorization.classifier import _extract_merchant


def build_merchant_map(db: Session, user_id: int) -> Dict[str, str]:
    """
    Aggregate user feedback by merchant and find the dominant category.
    Used by ``classify_transaction`` for fast personalisation.
    """
    from app.models import TransactionFeedback

    rows = (
        db.query(TransactionFeedback)
        .filter(TransactionFeedback.user_id == user_id)
        .all()
    )
    if not rows:
        return {}

    per_merchant: Dict[str, Counter] = {}
    for row in rows:
        merchant = _extract_merchant(row.description or "") or row.merchant
        if not merchant:
            continue
        per_merchant.setdefault(merchant, Counter())[row.final_category] += 1

    return {
        merchant: counter.most_common(1)[0][0]
        for merchant, counter in per_merchant.items()
        if counter.most_common(1)[0][1] >= 2  # require at least 2 corroborations
    }
