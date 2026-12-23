from sqlalchemy import Column, Float, Integer, JSON, String
from app.db.database import Base


class TransactionAudit(Base):
    __tablename__ = "transaction_audits"

    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(String(64), unique=True, index=True, nullable=False)
    user_id = Column(String(64), index=True, nullable=False)
    amount = Column(Float, nullable=False)
    merchant_category = Column(String(64), nullable=False)
    fraud_score = Column(Float, nullable=False)
    decision = Column(String(16), nullable=False)
    reasons = Column(JSON, nullable=True)
    latency_ms = Column(Float, nullable=False)
    timestamp = Column(Integer, nullable=False)
