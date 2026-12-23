import time
from fastapi import APIRouter, BackgroundTasks, Request
from app.db.database import AsyncSessionLocal
from app.db.models import TransactionAudit
from app.schemas import ScoreResponse, TransactionRequest

router = APIRouter(prefix="/api/v1")


async def save_audit_log(payload: dict) -> None:
    async with AsyncSessionLocal() as session:
        record = TransactionAudit(**payload)
        session.add(record)
        await session.commit()


@router.get("/health")
async def health_check(request: Request):
    redis_ok = await request.app.state.feature_store.ping()
    return {"status": "ok" if redis_ok else "degraded", "redis": redis_ok}


@router.post("/score", response_model=ScoreResponse)
async def score_transaction(
    tx: TransactionRequest,
    request: Request,
    background_tasks: BackgroundTasks,
):
    start = time.perf_counter()

    feature_store = request.app.state.feature_store
    inference = request.app.state.inference
    explainer = request.app.state.explainer

    rt_features = await feature_store.get_and_update_features(
        user_id=tx.user_id,
        tx_id=tx.transaction_id,
        amount=tx.amount,
        lat=tx.lat,
        lon=tx.lon,
        ts=tx.timestamp,
    )

    vector = inference.build_feature_vector(tx.model_dump(), rt_features)
    fraud_score, decision = inference.score(vector)

    reasons = []
    if decision in ("REVIEW", "DECLINE"):
        reasons = explainer.explain_top_k(vector, k=3)

    latency_ms = round((time.perf_counter() - start) * 1000, 2)

    background_tasks.add_task(
        save_audit_log,
        {
            "transaction_id": tx.transaction_id,
            "user_id": tx.user_id,
            "amount": tx.amount,
            "merchant_category": tx.merchant_category,
            "fraud_score": round(fraud_score, 4),
            "decision": decision,
            "reasons": [r.model_dump() for r in reasons],
            "latency_ms": latency_ms,
            "timestamp": tx.timestamp,
        },
    )

    return ScoreResponse(
        transaction_id=tx.transaction_id,
        user_id=tx.user_id,
        fraud_score=round(fraud_score, 4),
        decision=decision,
        reasons=reasons,
        latency_ms=latency_ms,
    )
