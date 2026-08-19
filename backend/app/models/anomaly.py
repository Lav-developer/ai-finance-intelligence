from datetime import datetime
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text, Date
from sqlalchemy.orm import relationship

from app.db.session import Base


class Anomaly(Base):
    """
    Anomaly record. One per detected unusual transaction.  We avoid the
    word "fraud" in user-facing language; the platform labels anomalies as
    "unusual activity" with an evidence-based explanation.
    """
    __tablename__ = "anomalies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False, index=True)

    severity = Column(String(10), nullable=False, default="medium")  # low | medium | high
    anomaly_score = Column(Float, nullable=False, default=0.0)
    method = Column(String(40), nullable=False, default="zscore")
    reason = Column(String(255), nullable=False)
    expected_value = Column(Float, nullable=True)
    actual_value = Column(Float, nullable=True)
    deviation_factor = Column(Float, nullable=True)
    detected_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    transaction_date = Column(Date, nullable=True)
    is_reviewed = Column(Integer, nullable=False, default=0)
    notes = Column(Text, nullable=True)

    user = relationship("User", back_populates="anomalies")
