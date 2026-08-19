"""AI assistant endpoints."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import AIConversation, AIMessage, User
from app.schemas.ai import ChatMessageRequest, ChatMessageResponse
from app.services.assistant import chat as chat_service
from app.services.recommendations import generate_recommendations

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/conversations", summary="List the user's conversations.")
def list_conversations(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (
        db.query(AIConversation)
        .filter(AIConversation.user_id == user.id)
        .order_by(AIConversation.updated_at.desc())
        .limit(50)
        .all()
    )
    return {
        "items": [
            {
                "id": c.id,
                "title": c.title,
                "created_at": c.created_at,
                "updated_at": c.updated_at,
            }
            for c in rows
        ]
    }


@router.get("/conversations/{conversation_id}/messages")
def list_messages(conversation_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = (
        db.query(AIConversation)
        .filter(AIConversation.id == conversation_id, AIConversation.user_id == user.id)
        .first()
    )
    if not c:
        raise HTTPException(404, "Conversation not found.")
    messages = (
        db.query(AIMessage)
        .filter(AIMessage.conversation_id == c.id)
        .order_by(AIMessage.created_at.asc())
        .all()
    )
    return {
        "conversation": {"id": c.id, "title": c.title, "created_at": c.created_at, "updated_at": c.updated_at},
        "items": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "intent": m.intent,
                "structured_payload": m.structured_payload,
                "sources": m.sources,
                "provider": m.provider,
                "latency_ms": m.latency_ms,
                "created_at": m.created_at,
            }
            for m in messages
        ],
    }


@router.post("/chat", response_model=ChatMessageResponse, summary="Send a message to the AI assistant.")
def chat_endpoint(
    payload: ChatMessageRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = chat_service(db, user_id=user.id, message=payload.message, conversation_id=payload.conversation_id)
    return ChatMessageResponse(**result)


@router.get("/recommendations", summary="Generate up-to-date recommendations from current data.")
def recommendations(db: Session = Depends(get_db), user: User = Depends(get_current_user), period_months: int = 6):
    return {"items": generate_recommendations(db, user.id, period_months=period_months)}
