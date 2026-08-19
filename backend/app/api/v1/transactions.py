"""Transaction CRUD + bulk update."""
from datetime import date, datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.ml.categorization.classifier import classify_transaction
from app.ml.categorization.merchant_memory import build_merchant_map
from app.models import Category, Transaction, TransactionFeedback, User
from app.schemas.transaction import (
    TransactionBulkUpdateRequest,
    TransactionCreate,
    TransactionListResponse,
    TransactionPublic,
    TransactionUpdate,
)
from app.services.transaction_service import compute_tx_hash

router = APIRouter(prefix="/transactions", tags=["transactions"])


def _to_public(tx: Transaction) -> TransactionPublic:
    return TransactionPublic.model_validate(tx)


@router.get("", response_model=TransactionListResponse)
def list_transactions(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=200),
    transaction_type: Optional[str] = Query(None, pattern="^(income|expense)$"),
    category: Optional[str] = None,
    merchant: Optional[str] = None,
    account_id: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    search: Optional[str] = None,
    is_anomaly: Optional[int] = None,
    min_confidence: Optional[float] = None,
    sort: Optional[str] = Query(None, pattern="^(date_asc|date_desc|amount_asc|amount_desc)$"),
):
    base = db.query(Transaction).filter(Transaction.user_id == user.id)
    if transaction_type:
        base = base.filter(Transaction.transaction_type == transaction_type)
    if category:
        base = base.filter(Transaction.category == category)
    if merchant:
        base = base.filter(Transaction.merchant.ilike(f"%{merchant}%"))
    if account_id:
        base = base.filter(Transaction.account_id == account_id)
    if start_date:
        base = base.filter(Transaction.transaction_date >= start_date)
    if end_date:
        base = base.filter(Transaction.transaction_date <= end_date)
    if is_anomaly is not None:
        base = base.filter(Transaction.is_anomaly == is_anomaly)
    if min_confidence is not None:
        base = base.filter(or_(Transaction.confidence_score.is_(None), Transaction.confidence_score >= min_confidence))
    if search:
        like = f"%{search}%"
        base = base.filter(or_(
            Transaction.description.ilike(like),
            Transaction.merchant.ilike(like),
            Transaction.category.ilike(like),
        ))

    total = base.count()
    if sort == "date_asc":
        order = Transaction.transaction_date.asc(), Transaction.id.asc()
    elif sort == "amount_asc":
        order = Transaction.amount.asc(), Transaction.id.asc()
    elif sort == "amount_desc":
        order = Transaction.amount.desc(), Transaction.id.asc()
    else:
        order = Transaction.transaction_date.desc(), Transaction.id.desc()
    rows = base.order_by(*order).offset((page - 1) * page_size).limit(page_size).all()
    return TransactionListResponse(
        items=[_to_public(t) for t in rows],
        total=total,
        page=page,
        page_size=page_size,
        has_more=(page * page_size) < total,
    )


@router.post("", response_model=TransactionPublic, status_code=201)
def create_transaction(payload: TransactionCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if payload.account_id:
        existing_acc = db.query(__import__("app.models", fromlist=["Account"]).Account).filter_by(id=payload.account_id, user_id=user.id).first()
        if not existing_acc:
            raise HTTPException(status_code=404, detail="Account not found.")

    # Auto-categorize if missing
    category_name = payload.category
    confidence = 1.0 if category_name else None
    method_used = "user" if category_name else None
    if not category_name:
        mm = build_merchant_map(db, user.id)
        classification = classify_transaction(payload.description, payload.transaction_type, user_merchant_map=mm)
        if classification.category:
            cat = (
                db.query(Category)
                .filter(Category.user_id == user.id, Category.name == classification.category)
                .first()
            )
            if not cat:
                cat = Category(user_id=user.id, name=classification.category)
                db.add(cat)
                db.flush()
            category_name = cat.name
            confidence = classification.confidence
            method_used = classification.method

    merchant = payload.merchant
    if not merchant:
        from app.ml.categorization.classifier import _normalize_text
        merchant = _normalize_text(payload.description).split("/")[0][:80] or None

    account_name = None
    if payload.account_id:
        acc = db.query(__import__("app.models", fromlist=["Account"]).Account).filter_by(id=payload.account_id, user_id=user.id).first()
        if acc:
            account_name = acc.name

    tx = Transaction(
        user_id=user.id,
        account_id=payload.account_id,
        transaction_date=payload.transaction_date,
        description=payload.description.strip()[:255],
        amount=payload.amount,
        transaction_type=payload.transaction_type,
        category=category_name,
        subcategory=payload.subcategory,
        merchant=merchant,
        currency=payload.currency.upper()[:3],
        source="manual",
        confidence_score=confidence,
        classification_method=method_used,
        notes=payload.notes,
        tx_hash=compute_tx_hash(
            user_id=user.id,
            account_name=account_name,
            description=payload.description,
            tx_date=payload.transaction_date,
            amount=payload.amount,
        ),
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return _to_public(tx)


@router.patch("/{tx_id}", response_model=TransactionPublic)
def update_transaction(
    tx_id: int,
    payload: TransactionUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    tx = db.query(Transaction).filter(Transaction.id == tx_id, Transaction.user_id == user.id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found.")
    data = payload.model_dump(exclude_unset=True)
    old_category = tx.category
    if "category" in data and data["category"] and data["category"] != old_category:
        cat = (
            db.query(Category)
            .filter(Category.user_id == user.id, Category.name == data["category"])
            .first()
        )
        if not cat:
            cat = Category(user_id=user.id, name=data["category"])
            db.add(cat)
            db.flush()
        data["category"] = cat.name
    for k, v in data.items():
        if v is not None and hasattr(tx, k):
            setattr(tx, k, v)
    # If category changed, log a feedback row.
    if "category" in data and data["category"] and data["category"] != old_category:
        feedback = TransactionFeedback(
            user_id=user.id,
            transaction_id=tx.id,
            predicted_category=old_category,
            final_category=data["category"],
            predicted_confidence=tx.confidence_score,
            method="user",
            description=tx.description,
            merchant=tx.merchant,
        )
        db.add(feedback)
    db.commit()
    db.refresh(tx)
    return _to_public(tx)


@router.delete("/{tx_id}", status_code=204)
def delete_transaction(tx_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    tx = db.query(Transaction).filter(Transaction.id == tx_id, Transaction.user_id == user.id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found.")
    db.delete(tx)
    db.commit()
    return None


@router.post("/bulk-update", response_model=dict)
def bulk_update(
    payload: TransactionBulkUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not payload.ids:
        return {"updated": 0}
    rows = (
        db.query(Transaction)
        .filter(Transaction.user_id == user.id, Transaction.id.in_(payload.ids))
        .all()
    )
    updates = 0
    for tx in rows:
        before_category = tx.category
        if payload.category and payload.category != before_category:
            cat = (
                db.query(Category)
                .filter(Category.user_id == user.id, Category.name == payload.category)
                .first()
            )
            if not cat:
                cat = Category(user_id=user.id, name=payload.category)
                db.add(cat)
                db.flush()
            tx.category = cat.name
            feedback = TransactionFeedback(
                user_id=user.id,
                transaction_id=tx.id,
                predicted_category=before_category,
                final_category=payload.category,
                predicted_confidence=tx.confidence_score,
                method="user",
                description=tx.description,
                merchant=tx.merchant,
            )
            db.add(feedback)
        if payload.subcategory:
            tx.subcategory = payload.subcategory
        if payload.merchant:
            tx.merchant = payload.merchant
        if payload.confidence_score is not None:
            tx.confidence_score = payload.confidence_score
            tx.classification_method = "user"
        updates += 1
    db.commit()
    return {"updated": updates}
