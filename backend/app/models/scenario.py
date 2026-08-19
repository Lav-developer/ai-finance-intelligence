from datetime import datetime
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from app.db.session import Base


class Scenario(Base):
    """
    A user-saved "what-if" scenario.  ``inputs`` are normalized deltas
    (e.g. {"monthly_income_pct": 10, "monthly_expense_pct": 15, "rent_delta": 3000}).
    ``results`` stores computed impacts on balance, savings, runway, etc.
    """
    __tablename__ = "scenarios"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(80), nullable=False)
    description = Column(Text, nullable=True)
    inputs = Column(JSON, nullable=False, default=dict)
    results = Column(JSON, nullable=False, default=dict)
    horizon_days = Column(Integer, nullable=False, default=90)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="scenarios")
