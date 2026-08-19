"""Transaction utility helpers used across services & routes."""
from __future__ import annotations

import hashlib
from datetime import date, datetime
from typing import Iterable, List, Optional, Tuple

from dateutil import parser as date_parser


def parse_date(value: str, fmt: Optional[str] = None) -> Optional[date]:
    """Parse a date from a string in either an explicit or flexible format."""
    if value is None:
        return None
    if isinstance(value, (date, datetime)):
        return value.date() if isinstance(value, datetime) else value
    text = str(value).strip()
    if not text:
        return None
    if fmt:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            return None
    try:
        return date_parser.parse(text, dayfirst=False).date()
    except Exception:
        return None


def parse_amount(value) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        return None
    # Strip currency symbols, thousand separators, spaces
    for ch in ["₹", "$", "€", "£", "¥", ",", " ", "INR", "USD", "EUR", "GBP"]:
        text = text.replace(ch, "")
    # Handle accounting-style negatives: trailing '-' or '(...)'
    if text.startswith("(") and text.endswith(")"):
        text = "-" + text[1:-1]
    if text.endswith("-"):
        text = "-" + text[:-1]
    try:
        return abs(float(text))
    except Exception:
        return None


def normalise_credit_debit(value: str) -> Optional[str]:
    """Translate bank-style ``Cr``/``Dr`` markers to ``income``/``expense``."""
    if value is None:
        return None
    v = str(value).strip().lower()
    if v in {"credit", "cr", "c", "deposit", "dep", "in", "+", "income"}:
        return "income"
    if v in {"debit", "dr", "d", "withdrawal", "wd", "w", "out", "-", "expense", "spent", "purchase"}:
        return "expense"
    return None


def compute_tx_hash(
    *,
    user_id: int,
    account_name: Optional[str],
    description: str,
    tx_date: date,
    amount: float,
) -> str:
    """Stable hash for duplicate detection."""
    text = f"{user_id}|{(account_name or '').lower()}|{(description or '').lower()}|{tx_date.isoformat()}|{amount:.2f}"
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def find_duplicates(
    existing_hashes: Iterable[str], candidate_hash: str
) -> bool:
    return candidate_hash in set(existing_hashes)


def coerce_str(value, *, default: str = "", max_len: int = 255) -> str:
    if value is None:
        return default
    s = str(value).strip()
    if len(s) > max_len:
        s = s[:max_len]
    return s or default
