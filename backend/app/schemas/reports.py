from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ReportSection(BaseModel):
    heading: str
    content: str
    data: Optional[Any] = None
    source: str = "model"  # model | fact | ai


class ReportCreateRequest(BaseModel):
    title: Optional[str] = None
    report_type: str = Field(default="monthly")  # monthly | quarterly | annual | custom
    period_start: Optional[str] = None
    period_end: Optional[str] = None


class ReportPublic(BaseModel):
    id: int
    title: str
    report_type: str
    period_start: str
    period_end: str
    sections: List[ReportSection]
    pdf_path: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
