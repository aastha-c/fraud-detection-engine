import math
import time
from typing import Dict
import redis.asyncio as redis


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


class RedisFeatureStore:
    def __init__(self, redis_url: str):
        self.client = redis.from_url(redis_url, decode_responses=True)

    async def get_and_update_features(
        self,
        user_id: str,
        tx_id: str,
        amount: float,
        lat: float,
        lon: float,
        ts: int,
    ) -> Dict[str, float]:
        key = f"user:{user_id}:tx_history"
        loc_key = f"user:{user_id}:last_loc"

        # Single pipelined round-trip for reading rolling windows
        pipe = self.client.pipeline(transaction=False)
        pipe.zcount(key, ts - 60, ts)
        pipe.zcount(key, ts - 600, ts)
        pipe.zcount(key, ts - 86400, ts)
        pipe.zrangebyscore(key, ts - 86400, ts)
        pipe.hgetall(loc_key)
        tx_1m, tx_10m, tx_24h, recent_members, last_loc = await pipe.execute()

        amounts = []
        for m in recent_members:
            try:
                amounts.append(float(m.split(":")[1]))
            except (IndexError, ValueError):
                continue

        avg_amount_24h = sum(amounts) / len(amounts) if amounts else amount
        amount_ratio = amount / max(avg_amount_24h, 1.0)

        distance_km = 0.0
        if last_loc and "lat" in last_loc and "lon" in last_loc:
            distance_km = haversine_km(
                float(last_loc["lat"]), float(last_loc["lon"]), lat, lon
            )

        # Update rolling window asynchronously after reading to avoid leakage
        update_pipe = self.client.pipeline(transaction=False)
        update_pipe.zadd(key, {f"{tx_id}:{amount:.2f}": ts})
        update_pipe.zremrangebyscore(key, 0, ts - 86400)
        update_pipe.expire(key, 86400)
        update_pipe.hset(loc_key, mapping={"lat": str(lat), "lon": str(lon), "ts": str(ts)})
        update_pipe.expire(loc_key, 86400)
        await update_pipe.execute()

        return {
            "tx_count_1m": float(tx_1m),
            "tx_count_10m": float(tx_10m),
            "tx_count_24h": float(tx_24h),
            "avg_amount_24h": float(avg_amount_24h),
            "amount_ratio_to_avg": float(amount_ratio),
            "distance_from_last_tx_km": float(distance_km),
        }

    async def ping(self) -> bool:
        return await self.client.ping()

    async def close(self) -> None:
        await self.client.aclose()
