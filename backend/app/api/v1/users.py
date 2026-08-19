"""User/profile routes (profile management / onboarding)."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Profile, User
from app.schemas.user import ProfileCreate, ProfilePublic, ProfileUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/profile", response_model=ProfilePublic, summary="Create / overwrite profile.")
def upsert_profile(
    payload: ProfileCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    profile = db.get(Profile, user.profile_id) if user.profile_id else None
    if profile is None:
        profile = Profile()
        db.add(profile)
        db.flush()
        user.profile_id = profile.id
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(profile, k, v)
    db.commit()
    db.refresh(profile)
    return profile


@router.patch("/profile", response_model=ProfilePublic)
def update_profile(
    payload: ProfileUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    profile = db.get(Profile, user.profile_id) if user.profile_id else None
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not yet created; POST /users/profile first.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        if v is not None:
            setattr(profile, k, v)
    db.commit()
    db.refresh(profile)
    return profile


@router.get("/profile", response_model=ProfilePublic)
def get_profile(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.profile_id:
        profile = db.get(Profile, user.profile_id)
        if profile:
            return profile
    # Return a sensible empty default so the frontend doesn't crash.
    now = datetime.utcnow()
    return ProfilePublic(
        id=0,
        user_type="individual",
        currency_code="INR",
        monthly_income_target=None,
        monthly_savings_target=None,
        financial_goal=None,
        risk_tolerance="moderate",
        created_at=now,
        updated_at=now,
    )
