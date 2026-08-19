from datetime import datetime
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import relationship

from app.db.session import Base


class RiskScore(Base):
    """
    Periodic financial-health score snapshot.  Each row stores an overall
    score (0..100) and component-level breakdown so the UI can show a
    transparent, fully explainable result.
    """
    __tablename__ = "risk_scores"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    overall_score = Column(Float, nullable=False, default=0.0)
    rating = Column(String(20), nullable=False, default="fair")  # poor | fair | good | excellent
    components = Column(JSON, nullable=False)  # {component_name: {score, weight, explanation}}
    computed_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)

    # Trailing-window information used for explainability
    period_months = Column(Integer, nullable=False, default=6)
    notes = Column(String(255), nullable=True)

    user = relationship("User", back_populates="risk_scores")
