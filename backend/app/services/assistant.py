"""The AI financial assistant orchestrator."""
from __future__ import annotations

import time
from datetime import datetime
from typing import Dict, List

from sqlalchemy.orm import Session

from app.ai_layer.llm_provider import get_provider
from app.config import settings
from app.models import AIConversation, AIMessage
from app.services.query_engine import (
    answer_question,
    explain_concept,
    fetch_knowledge,
)


_CONCEPT_KEYWORDS = [
    "what is", "what's", "define", "explain", "meaning of",
    "how does", "tells me about", "tell me about", "what are",
]


def _is_concept_question(text: str) -> bool:
    t = text.lower()
    if any(kw in t for kw in _CONCEPT_KEYWORDS):
        # Known topics that are explanatory
        topics = ["liquidity", "savings rate", "cash flow", "burn rate", "runway",
                  "debt-to-income", "dti", "working capital", "anomaly", "forecast",
                  "financial ratios", "savings", "budget", "expense ratio", "net worth"]
        if any(topic in t for topic in topics) and not any(kw in t for kw in ["did i", "did my", "my ", "last ", "this ", "in 20", "in 19"]):
            return True
    return False


def chat(db: Session, *, user_id: int, message: str, conversation_id: int | None = None) -> Dict:
    """Process a user message end-to-end and persist the conversation."""
    start = time.time()
    text = message.strip()
    if not text:
        return {"error": "Empty message"}

    # 1) Get or create conversation
    if conversation_id:
        convo = (
            db.query(AIConversation)
            .filter(AIConversation.id == conversation_id, AIConversation.user_id == user_id)
            .first()
        )
    else:
        convo = None
    if not convo:
        convo = AIConversation(user_id=user_id, title=text[:60])
        db.add(convo)
        db.flush()

    # 2) Persist user message
    user_msg = AIMessage(
        conversation_id=convo.id,
        role="user",
        content=text,
        created_at=datetime.utcnow(),
    )
    db.add(user_msg)
    db.flush()

    # 3) Decide between concept (RAG) or data query
    if _is_concept_question(text):
        result = explain_concept(text)
    else:
        result = answer_question(db, user_id, text)

    structured = result.get("structured", {}) or {}
    citations = result.get("citations", []) or []
    base_answer = result.get("answer", "I don't have that information right now.")
    intent = result.get("intent", "general")

    # 4) Optionally enrich with the LLM provider (kept optional — never required)
    provider = get_provider()
    extras: List[Dict] = []
    provider_used = provider.name
    if provider.name not in ("none",):
        system_prompt = (
            "You are a financial analytics assistant. The assistant operates on the user's "
            "actual transaction data. NEVER invent numbers. Use the structured result provided "
            "as the authoritative numerical answer.\n\n"
            "Tone: precise, concise, friendly. Acknowledge uncertainty when present. Distinguish "
            "facts from predictions. Don't give regulated financial advice."
        )
        user_prompt = (
            f"Question: {text}\n\n"
            f"Structured result: {structured}\n\n"
            f"Citations: {citations}\n\n"
            "Answer:\n"
        )
        llm_resp = provider.complete(system=system_prompt, user=user_prompt, max_tokens=350)
        if llm_resp.text:
            combined = f"{llm_resp.text.strip()}\n\n---\n**Data-grounded answer:** {base_answer}"
        else:
            combined = base_answer
    else:
        combined = base_answer

    latency_ms = int((time.time() - start) * 1000)

    # 5) Persist assistant message
    asst_msg = AIMessage(
        conversation_id=convo.id,
        role="assistant",
        content=combined,
        intent=intent,
        structured_payload=structured,
        sources=citations,
        provider=provider_used,
        latency_ms=latency_ms,
        created_at=datetime.utcnow(),
    )
    db.add(asst_msg)
    convo.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(asst_msg)
    db.refresh(user_msg)

    return {
        "conversation_id": convo.id,
        "user_message_id": user_msg.id,
        "assistant_message_id": asst_msg.id,
        "intent": intent,
        "structured": structured,
        "answer": combined,
        "citations": citations,
        "provider": provider_used,
        "latency_ms": latency_ms,
        "created_at": asst_msg.created_at,
    }
