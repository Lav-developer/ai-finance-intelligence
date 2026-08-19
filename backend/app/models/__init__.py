"""
SQLAlchemy ORM models.

All models live in a single declarative ``Base`` so they can be created
together via ``Base.metadata.create_all``. Foreign-key relationships are
declared explicitly to maintain referential integrity at the database layer.
"""
from app.models.user import User
from app.models.profile import Profile
from app.models.account import Account
from app.models.category import Category
from app.models.transaction import Transaction
from app.models.feedback import TransactionFeedback
from app.models.metrics import FinancialMetric
from app.models.forecast import Forecast
from app.models.anomaly import Anomaly
from app.models.risk_score import RiskScore
from app.models.scenario import Scenario
from app.models.report import Report
from app.models.ai import AIConversation, AIMessage
from app.models.audit import AuditLog
from app.models.knowledge import KnowledgeChunk

__all__ = [
    "User",
    "Profile",
    "Account",
    "Category",
    "Transaction",
    "TransactionFeedback",
    "FinancialMetric",
    "Forecast",
    "Anomaly",
    "RiskScore",
    "Scenario",
    "Report",
    "AIConversation",
    "AIMessage",
    "AuditLog",
    "KnowledgeChunk",
]
