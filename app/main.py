from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.api.routes import router
from app.config import settings
from app.db.database import init_db
from app.services.explainer import FraudExplainer
from app.services.feature_store import RedisFeatureStore
from app.services.inference import FraudInferenceService


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    app.state.feature_store = RedisFeatureStore(settings.REDIS_URL)
    app.state.inference = FraudInferenceService(
        model_path=settings.MODEL_PATH,
        metadata_path=settings.METADATA_PATH,
        review_th=settings.THRESHOLD_REVIEW,
        decline_th=settings.THRESHOLD_DECLINE,
    )
    app.state.explainer = FraudExplainer(
        model=app.state.inference.model,
        feature_names=app.state.inference.feature_names,
    )
    yield
    await app.state.feature_store.close()


app = FastAPI(
    title="Real-Time Fraud Detection Engine",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(router)
