"""
User/profile/account/category/transaction services.

These functions encapsulate business logic so route handlers remain thin
and easy to test.  Anything that requires a DB write happens here.
"""
from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Profile, User


DEFAULT_CATEGORIES = [
    ("Food & Dining", "Food", "#EF4444", "utensils"),
    ("Groceries", "Food", "#F87171", "shopping-cart"),
    ("Transportation", "Travel", "#F59E0B", "car"),
    ("Fuel", "Travel", "#FBBF24", "fuel"),
    ("Travel", "Travel", "#FCD34D", "plane"),
    ("Shopping", "Lifestyle", "#8B5CF6", "shopping-bag"),
    ("Entertainment", "Lifestyle", "#A78BFA", "film"),
    ("Subscriptions", "Lifestyle", "#C4B5FD", "repeat"),
    ("Healthcare", "Personal", "#10B981", "heart"),
    ("Personal Care", "Personal", "#34D399", "user"),
    ("Education", "Personal", "#22D3EE", "book"),
    ("Utilities", "Housing", "#3B82F6", "bolt"),
    ("Rent", "Housing", "#60A5FA", "home"),
    ("Insurance", "Finance", "#0EA5E9", "shield"),
    ("Loan Payment", "Finance", "#0284C7", "credit-card"),
    ("Investments", "Finance", "#14B8A6", "trending-up"),
    ("Bank Charges", "Finance", "#0F766E", "bank"),
    ("Taxes", "Finance", "#0D9488", "file-text"),
    ("Gifts & Donations", "Other", "#EC4899", "gift"),
    ("Family", "Personal", "#F472B6", "users"),
    ("Pets", "Personal", "#FB7185", "paw"),
    ("Salary", "Income", "#22C55E", "wallet"),
    ("Business Income", "Income", "#16A34A", "briefcase"),
    ("Freelance", "Income", "#15803D", "code"),
    ("Investment Income", "Income", "#166534", "bar-chart"),
    ("Refund", "Income", "#65A30D", "rotate-ccw"),
    ("Other", "Other", "#6B7280", "more-horizontal"),
]


def create_user_with_profile(
    db: Session,
    *,
    email: str,
    password: str,
    full_name: Optional[str] = None,
    profile_data: Optional[dict] = None,
) -> User:
    """Create a user, attach a profile and seed default categories."""
    user = User(
        email=email.lower().strip(),
        hashed_password=hash_password(password),
        full_name=(full_name or "").strip() or None,
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    db.flush()

    profile = Profile(
        user_type=(profile_data or {}).get("user_type", "individual"),
        currency_code=(profile_data or {}).get("currency_code", "INR"),
        monthly_income_target=(profile_data or {}).get("monthly_income_target"),
        monthly_savings_target=(profile_data or {}).get("monthly_savings_target"),
        financial_goal=(profile_data or {}).get("financial_goal"),
        risk_tolerance=(profile_data or {}).get("risk_tolerance", "moderate"),
    )
    db.add(profile)
    db.flush()
    user.profile_id = profile.id

    # Seed default categories so the platform always has a complete set.
    from app.models import Category

    seen = set()
    for name, parent, color, icon in DEFAULT_CATEGORIES:
        if name in seen:
            continue
        seen.add(name)
        cat = Category(
            user_id=user.id,
            name=name,
            parent_name=parent,
            color=color,
            icon=icon,
            is_default=1,
        )
        db.add(cat)
    db.commit()
    db.refresh(user)
    return user


def ensure_default_categories_for_user(db: Session, user_id: int) -> None:
    """Idempotently add any missing default categories for the given user."""
    from app.models import Category

    existing = {c.name for c in db.query(Category).filter(Category.user_id == user_id).all()}
    added = False
    for name, parent, color, icon in DEFAULT_CATEGORIES:
        if name in existing:
            continue
        db.add(Category(
            user_id=user_id,
            name=name,
            parent_name=parent,
            color=color,
            icon=icon,
            is_default=1,
        ))
        added = True
    if added:
        db.commit()


def update_user_profile(db: Session, user: User, data: dict) -> Profile:
    profile = db.get(Profile, user.profile_id) if user.profile_id else None
    if profile is None:
        profile = Profile()
        db.add(profile)
        db.flush()
        user.profile_id = profile.id
    for k, v in (data or {}).items():
        if v is not None and hasattr(profile, k):
            setattr(profile, k, v)
    db.commit()
    db.refresh(profile)
    return profile
