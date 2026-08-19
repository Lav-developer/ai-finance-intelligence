"""Synthetic data generator. Generates realistic per-user financial data.

This is the *only* script that creates demo data; the rest of the application
never uses hard-coded values.  The generated data is purely synthetic — no
real user information is included.

Generate four personas:
- student        (low income, high food spend)
- salaried       (steady income, balanced budget)
- freelancer     (variable income, business expenses)
- small_business (revenue + operating costs)
"""
from __future__ import annotations

import random
from datetime import date, timedelta
from typing import Dict, List

from app.config import settings
from app.db.session import SessionLocal
from app.models import Account, Transaction, User
from app.services.transaction_service import compute_tx_hash


PERSONAS: Dict[str, Dict] = {
    "student": {
        "monthly_income": 15000,
        "monthly_savings": 1500,
        "expense_budget": {
            "Food & Dining": 3500, "Groceries": 1200, "Transportation": 900,
            "Entertainment": 700, "Subscriptions": 400, "Education": 1500,
            "Utilities": 1300, "Rent": 4000, "Personal Care": 600, "Shopping": 800,
            "Healthcare": 400, "Other": 400,
        },
        "merchants": {
            "Food & Dining": ["Swiggy", "Zomato", "Campus Cafe"],
            "Groceries": ["BigBasket", "Blinkit", "LocalMart"],
            "Transportation": ["Uber", "Ola", "Metro Card"],
            "Entertainment": ["Netflix", "Spotify", "BookMyShow"],
            "Subscriptions": ["iCloud", "Adobe", "Coursera"],
            "Education": ["Coursera", "Vedantu", "Book Store"],
            "Utilities": ["Airtel", "Tata Power"],
            "Rent": ["Hostel Rent", "Apartment Owner"],
            "Personal Care": ["Salon", "Apollo Pharmacy"],
            "Shopping": ["Amazon", "Flipkart"],
            "Other": ["Miscellaneous"],
        },
    },
    "salaried": {
        "monthly_income": 60000,
        "monthly_savings": 12000,
        "expense_budget": {
            "Food & Dining": 6500, "Groceries": 4500, "Transportation": 3500,
            "Entertainment": 2200, "Subscriptions": 800, "Utilities": 3000,
            "Rent": 14000, "Insurance": 1200, "Loan Payment": 4500,
            "Personal Care": 1500, "Shopping": 4500, "Healthcare": 1500,
            "Travel": 5000, "Investments": 4000, "Bank Charges": 200, "Taxes": 1000,
        },
        "merchants": {
            "Food & Dining": ["Swiggy", "Zomato", "Barbeque Nation"],
            "Groceries": ["BigBasket", "DMart"],
            "Transportation": ["Uber", "Ola", "Indian Oil"],
            "Fuel": ["Indian Oil", "Hindustan Petroleum"],
            "Entertainment": ["Netflix", "Amazon Prime", "BookMyShow"],
            "Subscriptions": ["Spotify", "iCloud"],
            "Utilities": ["Airtel Broadband", "Tata Power", "BSNL"],
            "Rent": ["Apartment Rent"],
            "Insurance": ["LIC", "HDFC Ergo"],
            "Loan Payment": ["HDFC Bank", "ICICI Bank EMI"],
            "Personal Care": ["Nykaa", "Salon"],
            "Shopping": ["Amazon", "Flipkart", "Myntra"],
            "Healthcare": ["Apollo Pharmacy", "Pharmeasy"],
            "Travel": ["MakeMyTrip", "IRCTC"],
            "Investments": ["Zerodha", "Groww"],
            "Bank Charges": ["HDFC Bank", "ATM usage"],
            "Taxes": ["Income Tax"],
        },
    },
    "freelancer": {
        "monthly_income": 80000,
        "monthly_savings": 10000,
        "income_variability": 0.6,
        "expense_budget": {
            "Food & Dining": 5500, "Groceries": 3800, "Transportation": 2500,
            "Entertainment": 1500, "Subscriptions": 1200, "Utilities": 2500,
            "Rent": 12000, "Insurance": 1200, "Loan Payment": 3000,
            "Personal Care": 1000, "Shopping": 3000, "Healthcare": 1000,
            "Travel": 3000, "Investments": 3500, "Bank Charges": 300, "Taxes": 800,
            "Education": 1000,
        },
        "merchants": {
            "Food & Dining": ["Swiggy", "Zomato"],
            "Groceries": ["BigBasket", "Blinkit"],
            "Transportation": ["Uber", "Rapido"],
            "Entertainment": ["Netflix", "Spotify"],
            "Subscriptions": ["Adobe", "Notion", "Figma"],
            "Utilities": ["Airtel", "Jio Fiber"],
            "Rent": ["Studio Rent"],
            "Insurance": ["HDFC Ergo"],
            "Loan Payment": ["ICICI Bank EMI"],
            "Personal Care": ["Nykaa"],
            "Shopping": ["Amazon"],
            "Healthcare": ["Pharmeasy"],
            "Travel": ["MakeMyTrip", "IRCTC"],
            "Investments": ["Zerodha", "Groww"],
            "Bank Charges": ["ICICI Bank"],
            "Taxes": ["GST", "Income Tax"],
            "Education": ["Udemy", "Coursera"],
        },
    },
    "small_business": {
        "monthly_income": 160000,
        "monthly_savings": 12000,
        "income_variability": 0.3,
        "expense_budget": {
            "Rent": 25000, "Utilities": 6000, "Loan Payment": 8000, "Insurance": 1200,
            "Salaries": 60000, "Bank Charges": 500, "Taxes": 4000,
            "Travel": 5000, "Healthcare": 2000, "Personal Care": 1500,
            "Food & Dining": 4000, "Transportation": 4500, "Marketing": 4000,
            "Office Supplies": 2500, "Subscriptions": 1500, "Investments": 5000,
            "Other": 2000,
        },
        "merchants": {
            "Rent": ["Warehouse Rent"],
            "Utilities": ["Tata Power", "BSNL"],
            "Loan Payment": ["HDFC Bank EMI"],
            "Insurance": ["LIC"],
            "Salaries": ["Salary Disbursement"],
            "Bank Charges": ["HDFC Bank"],
            "Taxes": ["GST", "TDS"],
            "Travel": ["IRCTC", "MakeMyTrip"],
            "Healthcare": ["Apollo Pharmacy"],
            "Personal Care": ["Salon"],
            "Food & Dining": ["Swiggy", "Zomato"],
            "Transportation": ["Uber", "Indian Oil"],
            "Marketing": ["Google Ads", "Facebook Ads"],
            "Office Supplies": ["Amazon Business", "Flipkart"],
            "Subscriptions": ["Slack", "Zoom"],
            "Investments": ["Zerodha"],
            "Other": ["Miscellaneous"],
        },
    },
}


def _pick_merchant(category: str, merchants: Dict[str, List[str]]) -> str:
    options = merchants.get(category) or ["Misc"]
    return random.choice(options)


def _generate_balance_today(avg_monthly_income: float, avg_monthly_expense: float, variance: float = 0.5) -> float:
    monthly_surplus = max(0.0, avg_monthly_income - avg_monthly_expense)
    cumulative = monthly_surplus * random.uniform(3.0, 18.0)
    if random.random() < 0.5:
        cumulative += random.uniform(-variance, variance) * avg_monthly_income
    return max(0.0, round(cumulative, 2))


def _walk_expense_for_day(category: str, monthly_budget: float) -> float:
    daily_avg = monthly_budget / 30.0
    return max(0.0, daily_avg * random.uniform(0.2, 1.6))


def generate_synthetic_user_data(db, user: User, persona: str = "salaried") -> None:
    """Replace the user's data with a fresh synthetic dataset for the given persona."""
    for model in (
        Transaction,
        Account,
    ):
        db.query(model).filter(model.user_id == user.id).delete()
    db.commit()

    if persona not in PERSONAS:
        persona = "salaried"

    profile_data = PERSONAS[persona]
    budget = profile_data["expense_budget"]
    merchants = profile_data["merchants"]
    monthly_income = profile_data["monthly_income"]

    account = Account(
        user_id=user.id,
        name="Primary Checking",
        account_type=("checking" if persona != "small_business" else "business"),
        institution=("Sample Bank" if persona != "small_business" else "Business Bank"),
        currency="INR",
        opening_balance=_generate_balance_today(monthly_income, sum(budget.values())),
        current_balance=_generate_balance_today(monthly_income, sum(budget.values())),
    )
    db.add(account)
    db.flush()

    from app.services.user_service import ensure_default_categories_for_user
    ensure_default_categories_for_user(db, user.id)

    today = date.today()
    history_days = 365
    start = today - timedelta(days=history_days)

    # Income entries
    income_tx: List[Transaction] = []
    for m in range(history_days // 30 + 1):
        month_date = start + timedelta(days=m * 30)
        if month_date > today:
            continue
        primary_amount = monthly_income * random.uniform(0.95, 1.05)
        income_tx.append(Transaction(
            user_id=user.id,
            account_id=account.id,
            transaction_date=month_date.replace(day=min(5, 28)),
            description="Salary credit",
            amount=round(primary_amount, 2),
            transaction_type="income",
            category="Salary",
            merchant="Employer",
            currency="INR",
            source="seed",
            confidence_score=1.0,
            classification_method="user",
            tx_hash=compute_tx_hash(
                user_id=user.id, account_name=account.name,
                description="Salary credit",
                tx_date=month_date.replace(day=min(5, 28)),
                amount=round(primary_amount, 2),
            ),
        ))
        if random.random() < 0.4:
            bonus_amount = monthly_income * random.uniform(0.1, 0.4)
            income_tx.append(Transaction(
                user_id=user.id,
                account_id=account.id,
                transaction_date=month_date.replace(day=random.randint(8, 27)),
                description="Bonus payout",
                amount=round(bonus_amount, 2),
                transaction_type="income",
                category="Investment Income",
                merchant="Employer",
                currency="INR",
                source="seed",
                confidence_score=1.0,
                classification_method="user",
                tx_hash=compute_tx_hash(
                    user_id=user.id, account_name=account.name,
                    description="Bonus payout",
                    tx_date=month_date.replace(day=random.randint(8, 27)),
                    amount=round(bonus_amount, 2),
                ),
            ))
        if persona in ("freelancer", "small_business") and random.random() < 0.7:
            client_amount = monthly_income * random.uniform(0.2, 0.6)
            income_tx.append(Transaction(
                user_id=user.id,
                account_id=account.id,
                transaction_date=month_date.replace(day=random.randint(10, 28)),
                description="Client invoice",
                amount=round(client_amount, 2),
                transaction_type="income",
                category=("Freelance" if persona == "freelancer" else "Business Income"),
                merchant="Client",
                currency="INR",
                source="seed",
                confidence_score=1.0,
                classification_method="user",
                tx_hash=compute_tx_hash(
                    user_id=user.id, account_name=account.name,
                    description="Client invoice",
                    tx_date=month_date.replace(day=random.randint(10, 28)),
                    amount=round(client_amount, 2),
                ),
            ))

    # Expense entries
    expense_tx: List[Transaction] = []
    for m in range(history_days // 30 + 1):
        month_start = start + timedelta(days=m * 30)
        if month_start > today:
            continue
        for category, monthly_budget in budget.items():
            n = random.randint(4, 12) if monthly_budget > 2000 else random.randint(1, 5)
            for i in range(n):
                day_offset = random.randint(0, 27)
                tx_date = month_start + timedelta(days=day_offset)
                if tx_date > today:
                    continue
                amount = round(_walk_expense_for_day(category, monthly_budget), 2)
                if amount <= 0:
                    continue
                merchant = _pick_merchant(category, merchants)
                description = f"{merchant} - {category}"
                tx = Transaction(
                    user_id=user.id,
                    account_id=account.id,
                    transaction_date=tx_date,
                    description=description[:255],
                    amount=amount,
                    transaction_type="expense",
                    category=category,
                    merchant=merchant,
                    currency="INR",
                    source="seed",
                    confidence_score=round(random.uniform(0.7, 0.99), 3),
                    classification_method="rule" if random.random() > 0.3 else "merchant",
                    tx_hash=compute_tx_hash(
                        user_id=user.id, account_name=account.name,
                        description=description, tx_date=tx_date, amount=amount,
                    ),
                )
                expense_tx.append(tx)

    # Anomalies
    for m in range(history_days // 30 + 1):
        month_start = start + timedelta(days=random.randint(0, 27))
        if month_start > today:
            continue
        if random.random() < 0.6:
            cat = random.choice(list(budget.keys()))
            merchant = _pick_merchant(cat, merchants)
            amount = round(budget[cat] * random.uniform(3.0, 5.5), 2)
            tx = Transaction(
                user_id=user.id,
                account_id=account.id,
                transaction_date=month_start,
                description=f"{merchant} - {cat}",
                amount=amount,
                transaction_type="expense",
                category=cat,
                merchant=merchant,
                currency="INR",
                source="seed",
                confidence_score=round(random.uniform(0.7, 0.95), 3),
                classification_method="rule",
                tx_hash=compute_tx_hash(
                    user_id=user.id, account_name=account.name,
                    description=f"{merchant} - {cat}",
                    tx_date=month_start, amount=amount,
                ),
            )
            tx.is_anomaly = 1
            tx.anomaly_score = round(random.uniform(0.6, 0.95), 3)
            tx.anomaly_reason = "Outlier vs category baseline"
            expense_tx.append(tx)

    db.add_all(income_tx + expense_tx)
    total_income = sum(t.amount for t in income_tx)
    total_expense = sum(t.amount for t in expense_tx)
    account.current_balance = account.opening_balance + (total_income - total_expense)
    db.commit()
    user.is_verified = True
    db.commit()


def seed_demo_user() -> User:
    """Create a demo account with synthetic data; idempotent."""
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == settings.DEMO_USER_EMAIL).first()
        if existing:
            generate_synthetic_user_data(db, existing, persona="salaried")
            return existing
        from app.services.user_service import create_user_with_profile
        user = create_user_with_profile(
            db,
            email=settings.DEMO_USER_EMAIL,
            password=settings.DEMO_USER_PASSWORD,
            full_name="Demo User",
            profile_data={
                "user_type": "salaried",
                "currency_code": "INR",
                "monthly_income_target": 60000,
                "monthly_savings_target": 12000,
                "financial_goal": "Build 6-month emergency fund",
                "risk_tolerance": "moderate",
            },
        )
        generate_synthetic_user_data(db, user, persona="salaried")
        return user
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_user()
    print("Demo user created.")
