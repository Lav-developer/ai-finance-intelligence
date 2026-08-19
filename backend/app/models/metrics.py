from datetime import datetime
from sqlalchemy import Column, Date, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint, JSON
from sqlalchemy.orm import relationship

from app.db.session import Base


class FinancialMetric(Base):
    """
    Periodic snapshot of a user's financial metrics. Computed and stored
    separately from the raw transactions so the dashboard can be served
    quickly without re-aggregating transactions every time.
    """
    __tablename__ = "financial_metrics"
    __table_args__ = (UniqueConstraint("user_id", "period_start", "period_end", "period_type", name="uq_metric_window"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    period_type = Column(String(10), nullable=False, default="month")  # month | week | year

    total_income = Column(Float, nullable=False, default=0.0)
    total_expenses = Column(Float, nullable=False, default=0.0)
    net_cash_flow = Column(Float, nullable=False, default=0.0)
    savings_rate = Column(Float, nullable=False, default=0.0)
    burn_rate = Column(Float, nullable=False, default=0.0)
    runway_months = Column(Float, nullable=True)
    extras = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="metrics")
