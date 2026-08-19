"""
CSV import service.

Handles file upload, column auto-detection, validation, dedup, and
classification. The mapping is provided by the frontend (or auto-detected
on the preview endpoint), we normalise each row into the platform's
standard Transaction schema and persist.
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

import pandas as pd

from app.models import Account, Category, Transaction, TransactionFeedback, User
from app.ml.categorization.classifier import classify_transaction
from app.ml.categorization.merchant_memory import build_merchant_map
from app.services.transaction_service import (
    coerce_str,
    compute_tx_hash,
    normalise_credit_debit,
    parse_amount,
    parse_date,
)
from sqlalchemy.orm import Session

# Common synonyms used to auto-detect mapping columns.
COLUMN_SYNONYMS = {
    "date": ["date", "txn date", "transaction date", "transaction_date", "value date", "posting date"],
    "description": ["description", "narration", "details", "particulars", "memo", "transaction details", "remarks"],
    "amount": ["amount", "value", "txn amount", "transaction amount", "amt", "inr"],
    "transaction_type": ["type", "transaction type", "credit/debit", "dr/cr", "dr / cr", "direction"],
    "category": ["category", "tag"],
    "subcategory": ["subcategory", "sub-category", "sub category"],
    "merchant": ["merchant", "payee", "beneficiary", "from", "to"],
    "account": ["account", "account name", "account id"],
    "withdrawal": ["withdrawal", "withdrawals", "debit", "dr", "out", "spent", "purchase"],
    "deposit": ["deposit", "deposits", "credit", "cr", "in"],
}


@dataclass
class ImportStats:
    total_rows: int = 0
    imported: int = 0
    duplicates: int = 0
    invalid: int = 0
    income_total: float = 0.0
    expense_total: float = 0.0
    errors: List[str] = field(default_factory=list)


def _detect_column_map(columns: List[str]) -> Dict[str, Optional[str]]:
    """Best-effort auto-detection of columns from synonyms."""
    norm_cols = [c.strip().lower() for c in columns]
    detected: Dict[str, Optional[str]] = {}
    for canonical, synonyms in COLUMN_SYNONYMS.items():
        chosen: Optional[str] = None
        for syn in synonyms:
            if syn in norm_cols:
                chosen = columns[norm_cols.index(syn)]
                break
        if chosen is None:
            for i, col in enumerate(norm_cols):
                if any(syn in col for syn in synonyms):
                    chosen = columns[i]
                    break
        detected[canonical] = chosen
    return detected


def detect_mapping(payload: Dict[str, Optional[str]]) -> Dict[str, Optional[str]]:
    """Alias/normalise the mapping sent by the frontend."""
    norm = {k: v for k, v in payload.items() if v}
    type_strategy = norm.get("type_strategy", "single_column")
    if not type_strategy:
        type_strategy = "single_column"
    mapping = {
        "date": norm.get("date"),
        "description": norm.get("description"),
        "amount": norm.get("amount"),
        "transaction_type": norm.get("transaction_type"),
        "category": norm.get("category"),
        "subcategory": norm.get("subcategory"),
        "merchant": norm.get("merchant"),
        "account": norm.get("account"),
        "withdrawal_column": norm.get("withdrawal_column") or norm.get("withdrawal"),
        "deposit_column": norm.get("deposit_column") or norm.get("deposit"),
        "type_strategy": type_strategy,
    }
    return mapping


def preview_csv(content: bytes) -> Tuple[List[str], List[Dict], int]:
    """Parse a CSV into columns, sample rows and total row count."""
    text = None
    for enc in ("utf-8-sig", "utf-8", "latin-1", "cp1252"):
        try:
            text = content.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError("Could not decode CSV file.")
    reader = csv.reader(io.StringIO(text))
    rows = list(reader)
    if not rows:
        raise ValueError("CSV file is empty.")
    header = [h.strip() for h in rows[0]]
    sample = [dict(zip(header, r)) for r in rows[1:6]]
    total = max(0, len(rows) - 1)
    return header, sample, total


def auto_detect_mapping(header: List[str]) -> Dict[str, Optional[str]]:
    detected = _detect_column_map(header)
    strategy = "single_column"
    if not detected.get("amount") and (detected.get("withdrawal") or detected.get("deposit")):
        strategy = "split_withdrawal_deposit"
        detected["amount"] = None
    mapping = {
        "date": detected.get("date"),
        "description": detected.get("description"),
        "amount": detected.get("amount"),
        "transaction_type": detected.get("transaction_type") if strategy == "single_column" else None,
        "category": detected.get("category"),
        "subcategory": detected.get("subcategory"),
        "merchant": detected.get("merchant"),
        "account": detected.get("account"),
        "withdrawal_column": detected.get("withdrawal"),
        "deposit_column": detected.get("deposit"),
        "type_strategy": strategy,
    }
    return mapping


def _get_or_create_account(db: Session, user: User, name: str) -> Account:
    name = (name or "").strip() or "Default"
    acc = (
        db.query(Account)
        .filter(Account.user_id == user.id, Account.name.ilike(name))
        .first()
    )
    if acc:
        return acc
    acc = Account(
        user_id=user.id,
        name=name[:80],
        account_type="checking",
        currency="INR",
        opening_balance=0.0,
        current_balance=0.0,
    )
    db.add(acc)
    db.flush()
    return acc


def _get_or_create_category(db: Session, user: User, name: str) -> Optional[Category]:
    name = (name or "").strip()
    if not name:
        return None
    cat = (
        db.query(Category)
        .filter(Category.user_id == user.id, Category.name.ilike(name))
        .first()
    )
    if cat:
        return cat
    cat = Category(user_id=user.id, name=name[:60], color=None, icon=None, is_default=0)
    db.add(cat)
    db.flush()
    return cat


def _normalise_row(
    row: Dict,
    mapping: Dict[str, Optional[str]],
    *,
    date_format: Optional[str],
) -> Tuple[Optional[dict], Optional[str]]:
    """Turn one CSV row into a normalized transaction dict (or None)."""
    strategy = mapping.get("type_strategy", "single_column")

    # Description
    desc = coerce_str(row.get(mapping.get("description") or ""), default="") if mapping.get("description") else ""
    if not desc:
        return None, "Missing description"

    # Date
    raw_date = row.get(mapping.get("date") or "") if mapping.get("date") else None
    tx_date = parse_date(raw_date, fmt=date_format)
    if not tx_date:
        return None, f"Invalid date: {raw_date!r}"

    # Amount + type
    amount: Optional[float] = None
    transaction_type: Optional[str] = None
    if strategy == "single_column":
        raw_amount = row.get(mapping.get("amount") or "") if mapping.get("amount") else None
        amount = parse_amount(raw_amount)
        if amount is None:
            return None, f"Invalid amount: {raw_amount!r}"
        # If a separate type column is present, use it. Otherwise infer.
        if mapping.get("transaction_type"):
            transaction_type = normalise_credit_debit(row.get(mapping["transaction_type"]) or "")
        if transaction_type is None:
            # Heuristic: negative numbers → expense, positive → income
            raw_text = str(raw_amount or "")
            transaction_type = "expense" if raw_text.strip().startswith("-") else "income"
        amount = abs(amount)
    else:  # split withdrawal/deposit
        withdrawal = parse_amount(row.get(mapping.get("withdrawal_column") or "")) if mapping.get("withdrawal_column") else None
        deposit = parse_amount(row.get(mapping.get("deposit_column") or "")) if mapping.get("deposit_column") else None
        if withdrawal and withdrawal > 0:
            amount = withdrawal
            transaction_type = "expense"
        elif deposit and deposit > 0:
            amount = deposit
            transaction_type = "income"
        else:
            return None, "Both withdrawal and deposit are empty/zero."

    # Category / subcategory / merchant from the file (optional)
    category = coerce_str(row.get(mapping.get("category") or ""), default="", max_len=60) if mapping.get("category") else ""
    subcategory = coerce_str(row.get(mapping.get("subcategory") or ""), default="", max_len=60) if mapping.get("subcategory") else ""
    merchant = coerce_str(row.get(mapping.get("merchant") or ""), default="", max_len=80) if mapping.get("merchant") else ""

    # Category: prefer explicit value if provided
    existing_category = category.strip()
    if not existing_category:
        # Will be filled by classifier outside.
        existing_category = ""

    return {
        "description": desc[:255],
        "transaction_date": tx_date,
        "amount": round(float(amount), 2),
        "transaction_type": transaction_type,
        "category": existing_category or None,
        "subcategory": subcategory or None,
        "merchant": merchant or None,
    }, None


def import_csv(
    db: Session,
    user: User,
    content: bytes,
    mapping: Dict[str, Optional[str]],
    *,
    account_name: Optional[str] = None,
    currency: str = "INR",
    date_format: Optional[str] = None,
) -> ImportStats:
    """Parse a CSV file (bytes), normalize rows and insert transactions."""
    text = None
    for enc in ("utf-8-sig", "utf-8", "latin-1", "cp1252"):
        try:
            text = content.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError("Could not decode CSV file (try UTF-8 or Latin-1).")

    reader = csv.DictReader(io.StringIO(text))
    rows = [r for r in reader]
    stats = ImportStats(total_rows=len(rows))

    # Resolve account
    acc_name = account_name or mapping.get("account") or "Imported"
    account = _get_or_create_account(db, user, acc_name)
    account_name_clean = account.name

    # Pre-existing hashes for dedup
    existing_hashes: Set[str] = set(
        h for (h,) in db.query(Transaction.tx_hash).filter(
            Transaction.user_id == user.id, Transaction.tx_hash.isnot(None)
        ).all()
    )

    merchant_map = build_merchant_map(db, user.id)

    for idx, raw in enumerate(rows, start=1):
        norm, err = _normalise_row(raw, mapping, date_format=date_format)
        if err:
            stats.invalid += 1
            if len(stats.errors) < 50:
                stats.errors.append(f"Row {idx}: {err}")
            continue

        # Skip duplicates
        tx_hash = compute_tx_hash(
            user_id=user.id,
            account_name=account_name_clean,
            description=norm["description"],
            tx_date=norm["transaction_date"],
            amount=norm["amount"],
        )
        if tx_hash in existing_hashes:
            stats.duplicates += 1
            continue
        existing_hashes.add(tx_hash)

        category_name = norm["category"]
        confidence = None
        method_used = None
        if category_name:
            cat = _get_or_create_category(db, user, category_name)
            category_name = cat.name
            confidence = 1.0
            method_used = "user"
        else:
            classification = classify_transaction(
                norm["description"],
                norm["transaction_type"],
                user_merchant_map=merchant_map,
            )
            if classification.category:
                cat = _get_or_create_category(db, user, classification.category)
                category_name = cat.name
                confidence = classification.confidence
                method_used = classification.method

        # Auto merchant if not provided
        merchant = norm["merchant"]
        if not merchant:
            from app.ml.categorization.classifier import _normalize_text
            merchant = _normalize_text(norm["description"]).split("/")[0][:80] or None

        tx = Transaction(
            user_id=user.id,
            account_id=account.id,
            transaction_date=norm["transaction_date"],
            description=norm["description"],
            amount=norm["amount"],
            transaction_type=norm["transaction_type"],
            category=category_name,
            subcategory=norm["subcategory"],
            merchant=merchant,
            currency=currency.upper()[:3],
            source="csv",
            confidence_score=confidence,
            classification_method=method_used,
            tx_hash=tx_hash,
        )
        db.add(tx)
        if norm["transaction_type"] == "income":
            stats.income_total += norm["amount"]
        else:
            stats.expense_total += norm["amount"]
        stats.imported += 1

    # Adjust account balance with net flow (income - expenses)
    account.current_balance = (account.current_balance or 0.0) + (stats.income_total - stats.expense_total)
    db.commit()
    return stats
