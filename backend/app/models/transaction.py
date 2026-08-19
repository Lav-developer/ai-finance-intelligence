from datetime import datetime
from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.db.session import Base


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        Index("ix_tx_user_date", "user_id", "transaction_date"),
        Index("ix_tx_user_category", "user_id", "category"),
        Index("ix_tx_user_type", "user_id", "transaction_type"),
        Index("ix_tx_hash", "user_id", "tx_hash"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id", ondelete="SET NULL"), nullable=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)

    # Standardized fields
    transaction_date = Column(Date, nullable=False, index=True)
    description = Column(String(255), nullable=False)
    amount = Column(Float, nullable=False)  # always positive; type determines sign
    transaction_type = Column(String(10), nullable=False)  # income | expense
    category = Column(String(60), nullable=True)  # denormalized for fast aggregation
    subcategory = Column(String(60), nullable=True)
    merchant = Column(String(80), nullable=True, index=True)
    currency = Column(String(3), nullable=False, default="INR")
    source = Column(String(40), nullable=False, default="manual")  # csv | manual | api

    # Classification / ML
    confidence_score = Column(Float, nullable=True)  # 0..1
    classification_method = Column(String(20), nullable=True)  # rule | merchant | ml

    # Anomaly
    is_anomaly = Column(Integer, nullable=False, default=0)  # 0/1 boolean
    anomaly_score = Column(Float, nullable=True)
    anomaly_reason = Column(String(255), nullable=True)

    # Deduplication
    tx_hash = Column(String(64), nullable=True, index=True)

    notes = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="transactions")
    account = relationship("Account", back_populates="transactions")

    def __repr__(self) -> str:
        return f"<Transaction id={self.id} date={self.transaction_date} amount={self.amount} type={self.transaction_type}>"
