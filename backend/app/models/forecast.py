from datetime import datetime
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, JSON, String, Date
from sqlalchemy.orm import relationship

from app.db.session import Base


class Forecast(Base):
    """
    Cash-flow forecast snapshots produced by the forecasting engine.

    Each row stores the model type, horizon and a JSON payload of daily/
    monthly predicted income & expense points.
    """
    __tablename__ = "forecasts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    horizon_days = Column(Integer, nullable=False)  # 30 | 60 | 90
    model_type = Column(String(40), nullable=False, default="moving_average")
    generated_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    starting_balance = Column(Float, nullable=False, default=0.0)
    ending_balance_predicted = Column(Float, nullable=False, default=0.0)
    expected_income = Column(Float, nullable=False, default=0.0)
    expected_expenses = Column(Float, nullable=False, default=0.0)
    expected_savings = Column(Float, nullable=False, default=0.0)
    confidence_lower = Column(Float, nullable=True)  # lower-bound projected balance
    confidence_upper = Column(Float, nullable=True)
    payload = Column(JSON, nullable=True)  # series of point predictions

    user = relationship("User", back_populates="forecasts")
