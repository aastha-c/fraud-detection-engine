import json
import os
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score
from xgboost import XGBClassifier

FEATURES = [
    "amount",
    "log_amount",
    "hour_of_day",
    "merchant_category_code",
    "tx_count_1m",
    "tx_count_10m",
    "tx_count_24h",
    "avg_amount_24h",
    "amount_ratio_to_avg",
    "distance_from_last_tx_km",
]


def generate_synthetic_data(n_samples: int = 20000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    amount = rng.lognormal(mean=4.2, sigma=1.1, size=n_samples)
    hour_of_day = rng.integers(0, 24, size=n_samples)
    merchant_category_code = rng.integers(0, 7, size=n_samples)
    tx_count_1m = rng.poisson(0.15, size=n_samples)
    tx_count_10m = tx_count_1m + rng.poisson(0.5, size=n_samples)
    tx_count_24h = tx_count_10m + rng.poisson(2.5, size=n_samples)
    avg_amount_24h = np.maximum(10.0, amount * rng.uniform(0.6, 1.4, size=n_samples))
    amount_ratio_to_avg = amount / avg_amount_24h
    distance_from_last_tx_km = rng.exponential(scale=12.0, size=n_samples)

    # Synthetic fraud signal (~2% fraud rate)
    risk_logit = (
        -5.2
        + 0.9 * (tx_count_10m >= 4)
        + 1.3 * (amount_ratio_to_avg >= 2.5)
        + 1.1 * (distance_from_last_tx_km >= 100)
        + 0.7 * (merchant_category_code >= 4)
        + 0.5 * ((hour_of_day >= 1) & (hour_of_day <= 4))
    )
    prob = 1 / (1 + np.exp(-risk_logit))
    is_fraud = rng.binomial(1, prob)

    return pd.DataFrame(
        {
            "amount": amount,
            "log_amount": np.log1p(amount),
            "hour_of_day": hour_of_day,
            "merchant_category_code": merchant_category_code,
            "tx_count_1m": tx_count_1m,
            "tx_count_10m": tx_count_10m,
            "tx_count_24h": tx_count_24h,
            "avg_amount_24h": avg_amount_24h,
            "amount_ratio_to_avg": amount_ratio_to_avg,
            "distance_from_last_tx_km": distance_from_last_tx_km,
            "is_fraud": is_fraud,
        }
    )


def main():
    os.makedirs("models", exist_ok=True)
    df = generate_synthetic_data()

    # Time-based split (80% train, 20% test)
    split_idx = int(len(df) * 0.8)
    train_df, test_df = df.iloc[:split_idx], df.iloc[split_idx:]

    X_train, y_train = train_df[FEATURES], train_df["is_fraud"]
    X_test, y_test = test_df[FEATURES], test_df["is_fraud"]

    scale_pos_weight = float((y_train == 0).sum() / max((y_train == 1).sum(), 1))

    model = XGBClassifier(
        n_estimators=200,
        max_depth=5,
        learning_rate=0.05,
        scale_pos_weight=scale_pos_weight,
        eval_metric="aucpr",
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    y_pred_prob = model.predict_proba(X_test)[:, 1]
    pr_auc = average_precision_score(y_test, y_pred_prob)
    roc_auc = roc_auc_score(y_test, y_pred_prob)

    joblib.dump(model, "models/xgboost_fraud_v1.joblib")
    metadata = {
        "model_version": "v1.0.0",
        "features": FEATURES,
        "pr_auc": round(float(pr_auc), 4),
        "roc_auc": round(float(roc_auc), 4),
        "fraud_rate": round(float(y_train.mean()), 4),
    }
    with open("models/model_metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print(f"Saved model to models/xgboost_fraud_v1.joblib | PR-AUC={pr_auc:.4f} | ROC-AUC={roc_auc:.4f}")


if __name__ == "__main__":
    main()
