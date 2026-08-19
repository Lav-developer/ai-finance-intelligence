"""Security primitives: password hashing and JWT."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Optional

import bcrypt
from jose import jwt, JWTError

from app.config import settings

# Use bcrypt directly. The passlib+bcrypt 5.x combination has a known detection
# bug; using the library directly avoids that and keeps the implementation
# transparent and production-safe.
_BCRYPT_MAX_BYTES = 72  # bcrypt's input length limit


def _encode(plain: str) -> bytes:
    raw = plain.encode("utf-8")
    if len(raw) > _BCRYPT_MAX_BYTES:
        raw = raw[:_BCRYPT_MAX_BYTES]
    return raw


def hash_password(plain: str) -> str:
    salt = bcrypt.gensalt(rounds=settings.BCRYPT_ROUNDS)
    return bcrypt.hashpw(_encode(plain), salt).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(_encode(plain), hashed.encode("utf-8"))
    except Exception:
        return False


def create_access_token(subject: str | int, expires_minutes: Optional[int] = None, extra: Optional[dict] = None) -> str:
    expire = datetime.utcnow() + timedelta(minutes=expires_minutes or settings.JWT_EXPIRE_MINUTES)
    payload: dict[str, Any] = {"sub": str(subject), "exp": expire}
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        return None
