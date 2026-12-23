import asyncio
import random
import time
import httpx

URL = "http://localhost:8000/api/v1/score"


async def send_tx(client: httpx.AsyncClient, tx_id: str, user_id: str, amount: float, lat: float, lon: float, cat: str):
    payload = {
        "transaction_id": tx_id,
        "user_id": user_id,
        "amount": amount,
        "merchant_category": cat,
        "lat": lat,
        "lon": lon,
        "timestamp": int(time.time()),
    }
    resp = await client.post(URL, json=payload, timeout=10.0)
    data = resp.json()
    print(f"{tx_id} | {user_id} | {data.get('decision')} | score={data.get('fraud_score')} | {data.get('latency_ms')}ms")


async def main():
    async with httpx.AsyncClient() as client:
        # Normal traffic
        for i in range(5):
            await send_tx(client, f"tx_norm_{i}", f"user_{i}", random.uniform(15, 120), 28.61, 77.21, "grocery")
        # Simulated burst fraud from single user with sudden high amount & distant location
        for i in range(6):
            await send_tx(client, f"tx_burst_{i}", "user_99", 1800.0 + i * 200, 19.07 if i > 2 else 28.61, 72.87 if i > 2 else 77.21, "crypto")


if __name__ == "__main__":
    asyncio.run(main())
