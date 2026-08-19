from datetime import datetime
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.session import Base


class TransactionFeedback(Base):
    """
    Stored when the user corrects or confirms a category. Used as training
    data for downstream ML categorization models.
    """
    __tablename__ = "transaction_feedback"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False, index=True)
    predicted_category = Column(String(60), nullable=True)
    final_category = Column(String(60), nullable=False)
    predicted_confidence = Column(Float, nullable=True)
    method = Column(String(20), nullable=True)  # rule | merchant | ml | user
    description = Column(String(255), nullable=True)
    merchant = Column(String(80), nullable=True)
    notes = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    user = relationship("User", back_populates="feedback")
