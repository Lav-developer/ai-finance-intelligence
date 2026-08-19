"""Tests for password hashing & JWT helpers."""
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_round_trip():
    h = hash_password("verysecret")
    assert h != "verysecret"
    assert verify_password("verysecret", h)
    assert not verify_password("wrong", h)


def test_jwt_round_trip():
    token = create_access_token(42)
    decoded = decode_access_token(token)
    assert decoded is not None
    assert decoded["sub"] == "42"


def test_jwt_invalid():
    assert decode_access_token("garbage") is None
