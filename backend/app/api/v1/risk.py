"""Financial health risk endpoints."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import RiskScore, User
from app.services.financial_health import compute_financial_health, _build_score_explanation, _build_score_factors

router = APIRouter(prefix="/risk", tags=["risk"])


@router.get("", summary="Compute and return latest financial health score.")
def health(
    period_months: int = Query(6, ge=1, le=24),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return compute_financial_health(db, user.id, period_months=period_months)


@router.get("/history", summary="Recent health-score snapshots.")
def history(
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rows = (
        db.query(RiskScore)
        .filter(RiskScore.user_id == user.id)
        .order_by(RiskScore.computed_at.desc())
        .limit(limit)
        .all()
    )
    items = []
    for r in rows:
        items.append({
            "id": r.id,
            "overall_score": r.overall_score,
            "rating": r.rating,
            "components": r.components,
            "explanation": _build_score_explanation(r.components, r.rating),
            "factors": _build_score_factors(r.components),
            "computed_at": r.computed_at,
            "period_months": r.period_months,
        })
    return {"items": items}
