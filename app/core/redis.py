import json
import logging

import redis

from app.core.config import settings


logger = logging.getLogger(__name__)

redis_client = redis.Redis.from_url(
    settings.REDIS_URL,
    decode_responses=True,
)


def publish_job_update(job_id: str, data: dict) -> None:
    try:
        redis_client.publish(
            f"job_updates:{job_id}",
            json.dumps(data, default=str),
        )
    except redis.RedisError:
        logger.exception("Failed to publish update for job %s", job_id)
