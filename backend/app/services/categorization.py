"""Re-export of categorization helpers (kept under app.ml.categorization)."""
from app.ml.categorization.classifier import classify_transaction
from app.ml.categorization.merchant_memory import build_merchant_map

__all__ = ["classify_transaction", "build_merchant_map"]
