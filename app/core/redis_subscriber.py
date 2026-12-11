import json

import redis.asyncio as aioredis

from app.core.config import settings


async_redis_client = aioredis.Redis.from_url(
    settings.REDIS_URL,
    decode_responses=True,
)


async def subscribe_to_job_updates(job_id: str):
    pubsub = async_redis_client.pubsub()
    await pubsub.subscribe(f"job_updates:{job_id}")
    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                yield json.loads(message["data"])
    finally:
        await pubsub.unsubscribe(f"job_updates:{job_id}")
        await pubsub.aclose()
