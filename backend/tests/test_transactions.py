"""Transaction parsing helpers."""
from datetime import date

from app.services.transaction_service import (
    compute_tx_hash,
    normalise_credit_debit,
    parse_amount,
    parse_date,
)


def test_parse_amount_handles_currency_and_negatives():
    assert parse_amount("₹1,234.50") == 1234.5
    assert parse_amount("$ 2,000") == 2000.0
    assert parse_amount("(100.00)") == 100.0
    assert parse_amount("500-") == 500.0
    assert parse_amount(None) is None
    assert parse_amount("") is None


def test_parse_date_iso_and_other():
    assert parse_date("2024-01-31") == date(2024, 1, 31)
    assert parse_date("31/01/2024", "%d/%m/%Y") == date(2024, 1, 31)
    assert parse_date("") is None
    assert parse_date(None) is None


def test_normalise_credit_debit():
    assert normalise_credit_debit("Cr") == "income"
    assert normalise_credit_debit("DR") == "expense"
    assert normalise_credit_debit("Credit") == "income"
    assert normalise_credit_debit("withdrawal") == "expense"
    assert normalise_credit_debit(None) is None


def test_compute_tx_hash_stable():
    a = compute_tx_hash(user_id=1, account_name="X", description="d", tx_date=date(2024, 1, 1), amount=100.0)
    b = compute_tx_hash(user_id=1, account_name="X", description="d", tx_date=date(2024, 1, 1), amount=100.0)
    assert a == b
    assert len(a) == 64
