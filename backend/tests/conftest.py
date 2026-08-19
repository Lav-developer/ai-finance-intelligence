"""Pytest fixtures for the backend test suite.

Tests use an isolated SQLite DB per session and reset between tests where
appropriate. We rely on the FastAPI dependency overrides to inject a
synchronous session.
"""
from __future__ import annotations

import os
import tempfile
from typing import Generator

import pytest


# Set up an isolated temp DB BEFORE importing the app.
_db_fd, _db_path = tempfile.mkstemp(prefix="afi-test-", suffix=".db")
os.close(_db_fd)
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_db_path}")
os.environ.setdefault("JWT_SECRET", "test-secret-do-not-use")
os.environ.setdefault("SEED_DEMO_DATA", "false")


from app.db.session import Base, engine, SessionLocal  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _setup_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    try:
        os.unlink(_db_path)
    except Exception:
        pass


@pytest.fixture()
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client():
    from fastapi.testclient import TestClient

    with TestClient(app) as c:
        yield c
