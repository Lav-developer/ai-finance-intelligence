from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class HealthExplanationResponse(BaseModel):
    overall_score: float
    rating: str
    components: Dict[str, Dict]
    explanation: str
    computed_at: datetime
    period_months: int


class FinancialHealthResponse(BaseModel):
    overall_score: float
    rating: str
    components: Dict[str, Dict]
    explanation: str
    computed_at: datetime
    period_months: int
    factors: List[str] = Field(default_factory=list)

    class Config:
        arbitrary_types_allowed = True
