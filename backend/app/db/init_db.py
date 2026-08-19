"""Database init/seed helpers."""
from __future__ import annotations

import logging

from app.db.session import Base, SessionLocal, engine
from app.models import *  # noqa: F401,F403  -- ensure models are registered
from app.services.user_service import create_user_with_profile, ensure_default_categories_for_user

logger = logging.getLogger("afi.db")


def init_db() -> None:
    """Create all tables in the database."""
    Base.metadata.create_all(bind=engine)


def get_db_session():
    return SessionLocal()


if __name__ == "__main__":
    init_db()
    print("Database tables created.")
