from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel


class AnomalyDetail(BaseModel):
    id: int
    transaction_id: int
    severity: str
    anomaly_score: float
    method: str
    reason: str
    expected_value: Optional[float] = None
    actual_value: Optional[float] = None
    deviation_factor: Optional[float] = None
    transaction_date: Optional[date] = None
    is_reviewed: int
    transaction: Optional[dict] = None
    detected_at: datetime

    class Config:
        arbitrary_types_allowed = True


class AnomalyListResponse(BaseModel):
    items: List[AnomalyDetail]
    total: int
