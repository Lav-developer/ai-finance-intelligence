"""Settings route (profile + data-management + demo loader)."""
import os
import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.audit import record_event
from app.core.security import hash_password
from app.db.session import engine, get_db, Base
from app.models import (
    Account,
    AIConversation,
    AIMessage,
    Anomaly,
    AuditLog,
    Category,
    Forecast,
    Profile,
    Report,
    RiskScore,
    Scenario,
    Transaction,
    TransactionFeedback,
    User,
)
from app.services.user_service import ensure_default_categories_for_user, create_user_with_profile
from app.config import settings

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/ai-status", summary="Return AI provider status.")
def ai_status():
    return {
        "provider": settings.LLM_PROVIDER or "none",
        "model": settings.LLM_MODEL or "",
        "available": bool(settings.LLM_API_KEY and settings.LLM_PROVIDER not in ("", "none")),
        "message": (
            "Provider active."
            if settings.LLM_API_KEY and settings.LLM_PROVIDER not in ("", "none")
            else "No LLM configured — assistant uses structured templates. Set LLM_PROVIDER + LLM_API_KEY to enable richer natural-language explanations."
        ),
    }


@router.post("/clear-data", summary="Wipe all data for the current user (keeps the account).")
def clear_user_data(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Delete transactions, categories, forecasts, anomalies, scenarios, reports, AI conversations,
    feedback, risk-scores and audit logs. The user account is preserved."""
    for model in (
        Transaction,
        TransactionFeedback,
        Forecast,
        Anomaly,
        Scenario,
        Report,
        AIConversation,
        AIMessage,
        RiskScore,
        AuditLog,
        Category,
        Account,
    ):
        db.query(model).filter(model.user_id == user.id).delete()
    db.commit()
    ensure_default_categories_for_user(db, user.id)
    record_event(db, event="user.data_cleared", user_id=user.id, status="success")
    return {"ok": True}


@router.post("/load-demo-data", summary="Replace this user's data with synthetic demo data.")
def load_demo_data(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from app.scripts.seed_demo import generate_synthetic_user_data
    generate_synthetic_user_data(db, user)
    record_event(db, event="user.loaded_demo_data", user_id=user.id, status="success")
    return {"ok": True}


@router.post("/reset-all", summary="Reset the entire application (drop and recreate all tables, fresh state).")
def reset_all(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Admin-style operation: drop all tables, recreate them and reseed the currently logged-in user with demo data."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    from app.scripts.seed_demo import generate_synthetic_user_data
    ensure_default_categories_for_user(db, user.id)
    generate_synthetic_user_data(db, user)
    record_event(db, event="user.reset_all", user_id=user.id, status="success")
    return {"ok": True}
