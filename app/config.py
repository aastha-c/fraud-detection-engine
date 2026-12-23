from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    REDIS_URL: str = "redis://localhost:6379/0"
    DATABASE_URL: str = "postgresql+asyncpg://fraud_user:fraud_pass@localhost:5432/fraud_db"
    MODEL_PATH: str = "models/xgboost_fraud_v1.joblib"
    METADATA_PATH: str = "models/model_metadata.json"
    THRESHOLD_REVIEW: float = 0.30
    THRESHOLD_DECLINE: float = 0.75


settings = Settings()
