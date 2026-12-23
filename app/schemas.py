from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class TransactionRequest(BaseModel):
    transaction_id: str = Field(..., examples=["tx_1001"])
    user_id: str = Field(..., examples=["user_42"])
    amount: float = Field(..., gt=0, examples=[249.99])
    merchant_category: str = Field(..., examples=["electronics"])
    lat: float = Field(..., ge=-90, le=90, examples=[28.6139])
    lon: float = Field(..., ge=-180, le=180, examples=[77.2090])
    timestamp: int = Field(..., description="Unix epoch timestamp in seconds")


class RiskReason(BaseModel):
    feature: str
    impact: float


class ScoreResponse(BaseModel):
    transaction_id: str
    user_id: str
    fraud_score: float
    decision: Literal["APPROVE", "REVIEW", "DECLINE"]
    reasons: List[RiskReason] = []
    latency_ms: float
