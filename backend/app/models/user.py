from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.db.session import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(120), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)

    # Link to profile (one-to-one)
    profile_id = Column(Integer, ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    profile = relationship("Profile", foreign_keys=[profile_id], post_update=True, uselist=False)

    accounts = relationship("Account", back_populates="user", cascade="all,delete-orphan")
    transactions = relationship("Transaction", back_populates="user", cascade="all,delete-orphan")
    categories = relationship("Category", back_populates="user", cascade="all,delete-orphan")
    feedback = relationship("TransactionFeedback", back_populates="user", cascade="all,delete-orphan")
    metrics = relationship("FinancialMetric", back_populates="user", cascade="all,delete-orphan")
    forecasts = relationship("Forecast", back_populates="user", cascade="all,delete-orphan")
    anomalies = relationship("Anomaly", back_populates="user", cascade="all,delete-orphan")
    risk_scores = relationship("RiskScore", back_populates="user", cascade="all,delete-orphan")
    scenarios = relationship("Scenario", back_populates="user", cascade="all,delete-orphan")
    reports = relationship("Report", back_populates="user", cascade="all,delete-orphan")
    conversations = relationship("AIConversation", back_populates="user", cascade="all,delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all,delete-orphan")

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email}>"
