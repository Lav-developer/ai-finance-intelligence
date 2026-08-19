from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.db.session import Base


class Category(Base):
    """
    Categories are scoped per-user (the user can create their own names) but
    the platform also provides a fixed set of default categories that are
    seeded for every new user.  The combination (user_id, name) is unique.
    """
    __tablename__ = "categories"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_category_user_name"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(60), nullable=False, index=True)
    parent_name = Column(String(60), nullable=True)  # e.g. "Food & Dining" -> "Food"
    color = Column(String(7), nullable=True)  # hex color for charts
    icon = Column(String(40), nullable=True)
    is_default = Column(Integer, nullable=False, default=0)  # 0/1 boolean

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="categories")

    def __repr__(self) -> str:
        return f"<Category id={self.id} name={self.name}>"
