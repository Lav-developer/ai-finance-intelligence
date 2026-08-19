from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class ChatMessageRequest(BaseModel):
    conversation_id: Optional[int] = None
    message: str = Field(min_length=1, max_length=2000)


class CitationItem(BaseModel):
    type: str  # transaction | anomaly | category | knowledge | metric
    label: str
    detail: Optional[str] = None


class ChatMessageResponse(BaseModel):
    conversation_id: int
    user_message_id: int
    assistant_message_id: int
    intent: str
    structured: Optional[Dict] = None
    answer: str
    citations: List[CitationItem] = Field(default_factory=list)
    provider: Optional[str] = None
    latency_ms: int
    created_at: datetime

    class Config:
        arbitrary_types_allowed = True
