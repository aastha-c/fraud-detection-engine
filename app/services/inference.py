import json
import math
from typing import Dict, List, Tuple
import joblib
import numpy as np


CATEGORY_MAP = {
    "grocery": 0,
    "dining": 1,
    "travel": 2,
    "electronics": 3,
    "crypto": 4,
    "luxury": 5,
    "other": 6,
}


class FraudInferenceService:
    def __init__(self, model_path: str, metadata_path: str, review_th: float, decline_th: float):
        self.model = joblib.load(model_path)
        with open(metadata_path, "r", encoding="utf-8") as f:
            self.metadata = json.load(f)
        self.feature_names: List[str] = self.metadata["features"]
        self.review_th = review_th
        self.decline_th = decline_th

    def build_feature_vector(self, raw_tx: Dict, rt_features: Dict[str, float]) -> np.ndarray:
        amount = float(raw_tx["amount"])
        hour = (int(raw_tx["timestamp"]) // 3600) % 24
        cat_code = CATEGORY_MAP.get(raw_tx["merchant_category"].lower(), 6)

        feature_dict = {
            "amount": amount,
            "log_amount": math.log1p(amount),
            "hour_of_day": float(hour),
            "merchant_category_code": float(cat_code),
            "tx_count_1m": rt_features["tx_count_1m"],
            "tx_count_10m": rt_features["tx_count_10m"],
            "tx_count_24h": rt_features["tx_count_24h"],
            "avg_amount_24h": rt_features["avg_amount_24h"],
            "amount_ratio_to_avg": rt_features["amount_ratio_to_avg"],
            "distance_from_last_tx_km": rt_features["distance_from_last_tx_km"],
        }
        return np.array([[feature_dict[name] for name in self.feature_names]], dtype=np.float32)

    def score(self, features: np.ndarray) -> Tuple[float, str]:
        prob = float(self.model.predict_proba(features)[0][1])
        if prob >= self.decline_th:
            decision = "DECLINE"
        elif prob >= self.review_th:
            decision = "REVIEW"
        else:
            decision = "APPROVE"
        return prob, decision
