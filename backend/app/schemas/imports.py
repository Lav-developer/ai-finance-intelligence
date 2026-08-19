from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class CSVImportMapping(BaseModel):
    date: Optional[str] = None
    description: Optional[str] = None
    amount: Optional[str] = None
    transaction_type: Optional[str] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    merchant: Optional[str] = None
    account: Optional[str] = None
    type_strategy: str = Field(default="single_column")  # single_column | split_withdrawal_deposit
    withdrawal_column: Optional[str] = None
    deposit_column: Optional[str] = None
    date_format: Optional[str] = None        # e.g. "%Y-%m-%d"
    currency: str = Field(default="INR", min_length=3, max_length=3)
    default_account_name: Optional[str] = None


class CSVPreviewResponse(BaseModel):
    columns: List[str]
    sample_rows: List[Dict]
    suggested_mapping: CSVImportMapping
    total_rows: int


class CSVImportResponse(BaseModel):
    total_rows: int
    imported: int
    duplicates: int
    invalid: int
    income_total: float
    expense_total: float
    net_flow: float
    errors: List[str] = Field(default_factory=list)
    account_id: Optional[int] = None
