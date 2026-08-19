"""Date / period helpers used across the analytics surface."""
from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta
from typing import Dict, Iterable, Optional, Tuple


def parse_iso(d: Optional[str]) -> Optional[date]:
    if not d:
        return None
    try:
        return date.fromisoformat(d)
    except Exception:
        try:
            return datetime.fromisoformat(d).date()
        except Exception:
            return None


def month_key(d: date) -> str:
    return f"{d.year:04d}-{d.month:02d}"


def month_iter(start: date, end: date) -> Iterable[Tuple[str, date, date]]:
    cur = date(start.year, start.month, 1)
    while cur <= end:
        month_days = calendar.monthrange(cur.year, cur.month)[1]
        m_end = date(cur.year, cur.month, month_days)
        yield f"{cur.year:04d}-{cur.month:02d}", cur, m_end
        if cur.month == 12:
            cur = date(cur.year + 1, 1, 1)
        else:
            cur = date(cur.year, cur.month + 1, 1)


def range_dates(
    period: str,
    custom_start: Optional[date] = None,
    custom_end: Optional[date] = None,
) -> Tuple[date, date]:
    today = date.today()
    if period == "7d":
        return today - timedelta(days=6), today
    if period == "30d":
        return today - timedelta(days=29), today
    if period == "90d":
        return today - timedelta(days=89), today
    if period == "6m":
        return today - timedelta(days=182), today
    if period == "1y":
        return today - timedelta(days=364), today
    if period == "custom" and custom_start and custom_end:
        return custom_start, custom_end
    return today - timedelta(days=29), today


def previous_period(start: date, end: date) -> Tuple[date, date]:
    days = (end - start).days + 1
    prev_end = start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=days - 1)
    return prev_start, prev_end


def period_label(period: str) -> str:
    return {
        "7d": "Last 7 days",
        "30d": "Last 30 days",
        "90d": "Last 90 days",
        "6m": "Last 6 months",
        "1y": "Last year",
        "custom": "Custom range",
    }.get(period, "Last 30 days")
