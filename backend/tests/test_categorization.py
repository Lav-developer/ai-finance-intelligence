"""Categorisation engine tests."""
from app.ml.categorization.classifier import classify_transaction


def test_swiggy_is_food():
    r = classify_transaction("Swiggy order #12345", "expense")
    assert r.category == "Food & Dining"
    assert r.confidence > 0.85


def test_uber_is_transport():
    r = classify_transaction("UBER TRIP HELP.UBER.COM", "expense")
    assert r.category == "Transportation"
    assert r.confidence > 0.85


def test_salary_is_income():
    r = classify_transaction("Salary credit for May", "income")
    assert r.category == "Salary"


def test_fallback_other():
    r = classify_transaction("Unknown random transaction XYZ123", "expense")
    assert r.category is not None
    assert r.method in ("rule", "fallback")
