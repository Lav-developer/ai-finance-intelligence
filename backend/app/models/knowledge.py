from datetime import datetime
from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.dialects.sqlite import JSON as SQLITE_JSON
from sqlalchemy.types import JSON as GENERIC_JSON

from app.db.session import Base

# Use a JSON-compatible column. SQLAlchemy will pick the appropriate
# variant per driver; SQLite stores as TEXT under the hood.
JSONType = SQLITE_JSON().with_variant(GENERIC_JSON(), "postgresql")


class KnowledgeChunk(Base):
    """
    A small chunk of canonical financial-knowledge text used for RAG.
    Each chunk is global (not per-user) and never mixed with private data.
    """
    __tablename__ = "knowledge_chunks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    topic = Column(String(60), nullable=False, index=True)
    title = Column(String(120), nullable=False)
    content = Column(Text, nullable=False)
    tags = Column(JSONType, nullable=True)
    source = Column(String(80), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
