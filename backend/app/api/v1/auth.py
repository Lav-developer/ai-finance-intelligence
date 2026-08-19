"""Authentication routes."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_user
from app.core.audit import record_event
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.config import settings
from app.models import User, Profile
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserPublic
from app.services.user_service import create_user_with_profile, update_user_profile

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user, profile, and default categories.",
)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered.")

    user = create_user_with_profile(
        db,
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
    )
    record_event(
        db,
        event="user.registered",
        user_id=user.id,
        ip=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    token = create_access_token(user.id)
    return TokenResponse(access_token=token, expires_in=settings.JWT_EXPIRE_MINUTES * 60)


@router.post("/login", response_model=TokenResponse, summary="Exchange credentials for a JWT.")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not user.is_active or not verify_password(payload.password, user.hashed_password):
        record_event(
            db,
            event="user.login_failed",
            status="failure",
            ip=client_ip(request),
            user_agent=request.headers.get("user-agent"),
            detail=f"email={payload.email.lower()}",
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    record_event(
        db,
        event="user.login_succeeded",
        user_id=user.id,
        ip=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    token = create_access_token(user.id)
    return TokenResponse(access_token=token, expires_in=settings.JWT_EXPIRE_MINUTES * 60)


@router.get("/me", response_model=UserPublic, summary="Return authenticated user details.")
def read_me(current=Depends(get_current_user)):
    return current
