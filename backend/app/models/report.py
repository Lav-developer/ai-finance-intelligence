from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from app.db.session import Base


class Report(Base):
    """
    Generated financial report.  The JSON payload stores sections of the
    report and the PDF path.
    """
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(120), nullable=False)
    report_type = Column(String(40), nullable=False, default="monthly")  # monthly | quarterly | annual | custom
    period_start = Column(String(20), nullable=False)
    period_end = Column(String(20), nullable=False)
    sections = Column(JSON, nullable=False, default=dict)
    pdf_path = Column(String(255), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    user = relationship("User", back_populates="reports")
