from typing import List
import numpy as np
import shap
from app.schemas import RiskReason


class FraudExplainer:
    def __init__(self, model, feature_names: List[str]):
        self.explainer = shap.TreeExplainer(model)
        self.feature_names = feature_names

    def explain_top_k(self, features: np.ndarray, k: int = 3) -> List[RiskReason]:
        shap_vals = self.explainer.shap_values(features)
        vals = shap_vals[0] if isinstance(shap_vals, np.ndarray) and shap_vals.ndim == 2 else shap_vals
        pairs = sorted(
            zip(self.feature_names, vals),
            key=lambda x: abs(float(x[1])),
            reverse=True,
        )[:k]
        return [RiskReason(feature=name, impact=round(float(val), 4)) for name, val in pairs]
