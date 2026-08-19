"""
Transaction categorization engine.

This module is the entry point used by CSV importers and the transaction
creation pipeline.  It composes three classification strategies, in order:

1. **Merchant map** — exact merchant match from prior user feedback or
   commonly-known merchants (e.g. "Swiggy" → Food & Dining).  Highest
   confidence, deterministic.
2. **Rule-based keyword match** — regex / substring rules across known
   category keywords.  Reliable for common merchants.
3. **Heuristic fallback** — leverages amount/sign patterns to suggest a
   default category for income vs expense.  Lower confidence.

The classifier stores ``predicted_category``, ``confidence_score`` and
``classification_method`` on each transaction.  User corrections are stored
as ``TransactionFeedback`` rows and feed back into the merchant map.  When
sufficient feedback accumulates, an ML classifier can be trained (see
``backend/app/ml/categorization/train.py``) and inserted in this same
pipeline without changing call-sites.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

# ------------------------------------------------------------------- rules
# Keyword → category, ordered by specificity (most specific first).
# Sources of truth: standard categorisations from common Indian/global banks
# plus a curated internal list.
KEYWORD_RULES: List[Tuple[str, str]] = [
    # Food & Dining
    ("swiggy", "Food & Dining"),
    ("zomato", "Food & Dining"),
    ("foodpanda", "Food & Dining"),
    ("uber eats", "Food & Dining"),
    ("doordash", "Food & Dining"),
    ("restaurant", "Food & Dining"),
    ("cafe", "Food & Dining"),
    ("coffee", "Food & Dining"),
    ("starbucks", "Food & Dining"),
    ("mcdonald", "Food & Dining"),
    ("kfc", "Food & Dining"),
    ("subway", "Food & Dining"),
    ("dominos", "Food & Dining"),
    ("pizza", "Food & Dining"),
    ("dining", "Food & Dining"),
    ("bar &", "Food & Dining"),
    # Groceries
    ("bigbasket", "Groceries"),
    ("blinkit", "Groceries"),
    ("grofers", "Groceries"),
    ("instamart", "Groceries"),
    ("dmart", "Groceries"),
    ("reliance fresh", "Groceries"),
    ("more retail", "Groceries"),
    ("grocer", "Groceries"),
    ("supermarket", "Groceries"),
    # Transportation
    ("uber", "Transportation"),
    ("ola", "Transportation"),
    ("rapido", "Transportation"),
    ("lyft", "Transportation"),
    ("metro", "Transportation"),
    ("irctc", "Transportation"),
    ("railway", "Transportation"),
    ("rail ticket", "Transportation"),
    ("local train", "Transportation"),
    ("bus ticket", "Transportation"),
    ("redbus", "Transportation"),
    ("abhibus", "Transportation"),
    # Fuel
    ("indian oil", "Fuel"),
    ("bharat petroleum", "Fuel"),
    ("hindustan petroleum", "Fuel"),
    ("hpcl", "Fuel"),
    ("bpcl", "Fuel"),
    ("iocl", "Fuel"),
    ("shell fuel", "Fuel"),
    ("petrol", "Fuel"),
    ("diesel", "Fuel"),
    ("fuel", "Fuel"),
    ("gas station", "Fuel"),
    # Travel
    ("makemytrip", "Travel"),
    ("goibibo", "Travel"),
    ("yatra", "Travel"),
    ("cleartrip", "Travel"),
    ("booking.com", "Travel"),
    ("expedia", "Travel"),
    ("airbnb", "Travel"),
    ("hotels.com", "Travel"),
    ("hotel", "Travel"),
    ("flight", "Travel"),
    ("airlines", "Travel"),
    ("emirates", "Travel"),
    ("indigo", "Travel"),
    ("spicejet", "Travel"),
    ("vistara", "Travel"),
    ("air india", "Travel"),
    # Shopping
    ("amazon", "Shopping"),
    ("flipkart", "Shopping"),
    ("myntra", "Shopping"),
    ("ajio", "Shopping"),
    ("nykaa", "Shopping"),
    ("snapdeal", "Shopping"),
    ("meesho", "Shopping"),
    ("aliexpress", "Shopping"),
    ("shein", "Shopping"),
    ("tata cliq", "Shopping"),
    ("croma", "Shopping"),
    ("reliance digital", "Shopping"),
    ("vijay sales", "Shopping"),
    # Entertainment
    ("netflix", "Entertainment"),
    ("prime video", "Entertainment"),
    ("hotstar", "Entertainment"),
    ("disney", "Entertainment"),
    ("spotify", "Entertainment"),
    ("wynk", "Entertainment"),
    ("gaana", "Entertainment"),
    ("bookmyshow", "Entertainment"),
    ("inox", "Entertainment"),
    ("pvr", "Entertainment"),
    ("cinema", "Entertainment"),
    ("movie", "Entertainment"),
    # Subscriptions
    ("subscription", "Subscriptions"),
    ("monthly plan", "Subscriptions"),
    ("annual plan", "Subscriptions"),
    ("icloud", "Subscriptions"),
    ("google one", "Subscriptions"),
    ("dropbox", "Subscriptions"),
    (" adobe", "Subscriptions"),
    # Healthcare
    ("apollo", "Healthcare"),
    ("medplus", "Healthcare"),
    ("pharmeasy", "Healthcare"),
    ("1mg", "Healthcare"),
    ("netmeds", "Healthcare"),
    ("practo", "Healthcare"),
    ("health", "Healthcare"),
    ("hospital", "Healthcare"),
    ("clinic", "Healthcare"),
    ("medic", "Healthcare"),
    ("pharmacy", "Healthcare"),
    ("doctor", "Healthcare"),
    # Personal Care
    ("salon", "Personal Care"),
    ("spa", "Personal Care"),
    ("bodycare", "Personal Care"),
    ("lifestyle store", "Personal Care"),
    # Education
    ("udemy", "Education"),
    ("coursera", "Education"),
    ("edx", "Education"),
    ("byju", "Education"),
    ("unacademy", "Education"),
    ("vedantu", "Education"),
    ("school fee", "Education"),
    ("college fee", "Education"),
    ("tuition", "Education"),
    ("exam fee", "Education"),
    ("course fee", "Education"),
    # Utilities
    ("electricity", "Utilities"),
    ("water bill", "Utilities"),
    ("gas bill", "Utilities"),
    ("broadband", "Utilities"),
    ("wifi", "Utilities"),
    ("jio fiber", "Utilities"),
    ("airtel", "Utilities"),
    ("recharge", "Utilities"),
    ("dth", "Utilities"),
    ("tata power", "Utilities"),
    ("bsnl", "Utilities"),
    ("postpaid", "Utilities"),
    ("prepaid", "Utilities"),
    ("mobile bill", "Utilities"),
    # Rent / Housing
    ("rent", "Rent"),
    ("maintenance", "Rent"),
    ("housing society", "Rent"),
    # Insurance
    ("insurance", "Insurance"),
    ("lic", "Insurance"),
    ("hdfc ergo", "Insurance"),
    ("icici lombard", "Insurance"),
    # Loan / Finance
    ("emi", "Loan Payment"),
    ("loan", "Loan Payment"),
    ("credit card payment", "Loan Payment"),
    ("hdfc bank", "Bank Charges"),
    ("icici bank", "Bank Charges"),
    ("axis bank", "Bank Charges"),
    ("sbi card", "Bank Charges"),
    ("sbi bank", "Bank Charges"),
    ("kotak", "Bank Charges"),
    ("atm", "Bank Charges"),
    ("service charge", "Bank Charges"),
    ("annual fee", "Bank Charges"),
    ("finance charge", "Bank Charges"),
    # Investments
    ("zerodha", "Investments"),
    ("groww", "Investments"),
    ("upstox", "Investments"),
    ("angel one", "Investments"),
    ("mutual fund", "Investments"),
    ("sip", "Investments"),
    ("stocks", "Investments"),
    ("coin", "Investments"),
    # Income / Salary
    ("salary", "Salary"),
    ("payroll", "Salary"),
    ("wages", "Salary"),
    ("stipend", "Salary"),
    # Freelance / business
    ("invoice", "Freelance"),
    ("client payment", "Freelance"),
    ("consulting", "Freelance"),
    ("project fee", "Freelance"),
    # Refund / reversal
    ("refund", "Refund"),
    ("reversal", "Refund"),
    ("cashback", "Refund"),
    # Family / Pets
    ("pet", "Pets"),
    ("veterinary", "Pets"),
    # Gifts / charity
    ("donation", "Gifts & Donations"),
    ("ngo", "Gifts & Donations"),
    ("gift", "Gifts & Donations"),
    ("charity", "Gifts & Donations"),
]


# ------------------------------------------------------- canonical merchants
# Specific merchant strings → category (used by the merchant map layer)
KNOWN_MERCHANTS: Dict[str, str] = {
    "swiggy": "Food & Dining",
    "zomato": "Food & Dining",
    "uber": "Transportation",
    "ola": "Transportation",
    "rapido": "Transportation",
    "indian oil": "Fuel",
    "amazon": "Shopping",
    "flipkart": "Shopping",
    "myntra": "Shopping",
    "netflix": "Entertainment",
    "spotify": "Entertainment",
    "hotstar": "Entertainment",
    "apollo pharmacy": "Healthcare",
    "pharmeasy": "Healthcare",
    "1mg": "Healthcare",
    "zerodha": "Investments",
    "groww": "Investments",
    "upstox": "Investments",
}


@dataclass
class ClassificationResult:
    category: Optional[str]
    confidence: float
    method: str  # merchant | rule | ml | fallback
    matched_pattern: Optional[str] = None


def _normalize_text(text: str) -> str:
    return " ".join((text or "").lower().split())


def _extract_merchant(description: str) -> Optional[str]:
    text = _normalize_text(description)
    # Strip common transaction prefixes / suffixes
    for token in [
        "upi/",
        "upi-",
        "pos ",
        "pos@",
        "neft/",
        "imps/",
        "ach ",
        "ach/",
        "atm ",
        "vtv/",
    ]:
        if token in text:
            text = text.split(token, 1)[-1]
    # Truncate at common transaction separators
    for sep in [" ref", " txn", "/ref", "**", " *"]:
        idx = text.find(sep)
        if idx > 0:
            text = text[:idx]
    return text.strip()


def classify_transaction(
    description: str,
    transaction_type: str,
    *,
    user_merchant_map: Optional[Dict[str, str]] = None,
) -> ClassificationResult:
    """
    Run the classification pipeline and return the best available result.

    Parameters
    ----------
    description:
        Raw merchant/narration string from the bank.
    transaction_type:
        ``income`` or ``expense`` — used as a fallback hint.
    user_merchant_map:
        Optional override map (e.g. learned from user feedback).  Always
        checked *before* the built-in rules.
    """
    description = description or ""
    user_merchant_map = user_merchant_map or {}
    normalized = _normalize_text(description)
    merchant = _extract_merchant(description) or normalized

    # 1. User feedback merchant map (highest signal)
    if merchant and merchant in user_merchant_map:
        return ClassificationResult(
            category=user_merchant_map[merchant],
            confidence=0.95,
            method="merchant",
            matched_pattern=merchant,
        )

    # 2. Known canonical merchants
    for key, cat in KNOWN_MERCHANTS.items():
        if key in normalized:
            return ClassificationResult(
                category=cat,
                confidence=0.92,
                method="merchant",
                matched_pattern=key,
            )

    # 3. Keyword rules (ordered most-specific first — first match wins)
    for keyword, cat in KEYWORD_RULES:
        if keyword in normalized:
            # higher confidence for longer / more specific keywords
            specificity = min(1.0, len(keyword) / 12.0)
            confidence = 0.65 + 0.25 * specificity
            return ClassificationResult(
                category=cat,
                confidence=round(confidence, 3),
                method="rule",
                matched_pattern=keyword,
            )

    # 4. Fallback by transaction type
    if transaction_type == "income":
        return ClassificationResult(
            category="Refund",
            confidence=0.25,
            method="fallback",
        )
    return ClassificationResult(
        category="Other",
        confidence=0.2,
        method="fallback",
    )
