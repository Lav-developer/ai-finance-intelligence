"""Audit logging helpers."""
from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models import AuditLog


def record_event(
    db: Session,
    *,
    event: str,
    user_id: Optional[int] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    status: str = "success",
    ip: Optional[str] = None,
    user_agent: Optional[str] = None,
    detail: Optional[str] = None,
) -> None:
    """Insert an audit row. Failures are swallowed to avoid breaking the
    caller — observability should never be the cause of a user-facing error.
    """
    try:
        entry = AuditLog(
            user_id=user_id,
            event=event,
            resource_type=resource_type,
            resource_id=resource_id,
            ip=ip,
            user_agent=(user_agent or "")[:255],
            status=status,
            detail=detail,
        )
        db.add(entry)
        db.commit()
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass
