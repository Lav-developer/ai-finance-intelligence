"""
Helper utilities for ORM models.

Keeps common ``id`` columns and timestamp mixins in one place.
"""
from datetime import datetime
from sqlalchemy import Column, DateTime, Integer
from sqlalchemy.orm import declared_attr


class TimestampMixin:
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )


class UserScopedMixin:
    """Adds an indexed ``user_id`` integer column."""

    @declared_attr
    def user_id(cls):
        return Column(Integer, nullable=False, index=True)
