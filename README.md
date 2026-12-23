# Real-Time Fraud Detection Engine

An end-to-end, low-latency payment fraud scoring API built with **FastAPI**, **XGBoost**, **SHAP**, **Redis**, **PostgreSQL**, and **Docker**. Designed to evaluate transactions under a **sub-50ms p95 latency budget** with real-time velocity features and human-readable risk explanations.

## Architecture

1. **FastAPI Gateway** validates incoming payment transactions via Pydantic.
2. **Redis Online Feature Store** uses Sorted Sets (`ZCOUNT` / `ZRANGEBYSCORE`) in a single pipelined round-trip to compute rolling `1m`, `10m`, and `24h` velocity, amount ratio to average, and Haversine travel distance.
3. **XGBoost Inference Engine** scores the transaction using cost-sensitive weights (`scale_pos_weight`) and applies risk thresholds:
   - `< 0.30`: `APPROVE`
   - `0.30 – 0.75`: `REVIEW`
   - `> 0.75`: `DECLINE`
4. **SHAP TreeExplainer** runs conditionally on `REVIEW`/`DECLINE` transactions to return the top 3 risk drivers.
5. **PostgreSQL Audit Log** persists scored transactions asynchronously via FastAPI `BackgroundTasks` so database I/O never blocks inference latency.

## Quick Start

### 1. Setup Environment
```bash
cp .env.example .env
```

### 2. Train the Initial Model
```bash
pip install -r requirements.txt
python scripts/train.py
```
This generates a synthetic imbalanced payment dataset, trains the XGBoost classifier, logs PR-AUC metrics, and saves artifacts to `models/`.

### 3. Run with Docker Compose
```bash
docker compose up --build -d
docker compose ps
```
API docs will be available at `http://localhost:8000/docs`.

### 4. Simulate Real-Time & Burst Fraud Traffic
```bash
python scripts/simulate_traffic.py
```

## Example Request (`POST /api/v1/score`)

```json
{
  "transaction_id": "tx_1001",
  "user_id": "user_42",
  "amount": 1250.00,
  "merchant_category": "electronics",
  "lat": 28.6139,
  "lon": 77.2090,
  "timestamp": 1735000000
}
```
