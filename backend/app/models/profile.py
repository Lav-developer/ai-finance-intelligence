from datetime import datetime
from sqlalchemy import Column, DateTime, Float, Integer, String

from app.db.session import Base


class Profile(Base):
    __tablename__ = "profiles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_type = Column(String(40), nullable=False, default="individual")
    # individual, student, salaried, freelancer, small_business
    currency_code = Column(String(3), nullable=False, default="INR")
    monthly_income_target = Column(Float, nullable=True)
    monthly_savings_target = Column(Float, nullable=True)
    financial_goal = Column(String(80), nullable=True)
    risk_tolerance = Column(String(20), nullable=True, default="moderate")

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<Profile id={self.id} user_type={self.user_type}>"
