"""Account routes."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Account, User
from app.schemas.account import AccountCreate, AccountPublic, AccountUpdate

router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.get("", response_model=List[AccountPublic])
def list_accounts(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return (
        db.query(Account)
        .filter(Account.user_id == user.id)
        .order_by(Account.created_at.asc())
        .all()
    )


@router.post("", response_model=AccountPublic, status_code=201)
def create_account(payload: AccountCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    acc = Account(
        user_id=user.id,
        name=payload.name.strip(),
        account_type=payload.account_type,
        institution=payload.institution,
        currency=payload.currency.upper(),
        opening_balance=payload.opening_balance,
        current_balance=payload.opening_balance,
    )
    db.add(acc)
    db.commit()
    db.refresh(acc)
    return acc


@router.patch("/{account_id}", response_model=AccountPublic)
def update_account(
    account_id: int,
    payload: AccountUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    acc = db.query(Account).filter(Account.id == account_id, Account.user_id == user.id).first()
    if not acc:
        raise HTTPException(status_code=404, detail="Account not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        if v is not None and hasattr(acc, k):
            setattr(acc, k, v)
    db.commit()
    db.refresh(acc)
    return acc


@router.delete("/{account_id}", status_code=204)
def delete_account(account_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    acc = db.query(Account).filter(Account.id == account_id, Account.user_id == user.id).first()
    if not acc:
        raise HTTPException(status_code=404, detail="Account not found.")
    db.delete(acc)
    db.commit()
    return None
