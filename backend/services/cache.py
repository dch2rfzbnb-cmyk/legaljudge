import hashlib
import json
import logging

import redis.asyncio as aioredis

from config import get_settings

logger = logging.getLogger(__name__)

_redis: aioredis.Redis | None = None


class Cache:
    @classmethod
    async def connect(cls) -> None:
        global _redis
        settings = get_settings()
        _redis = aioredis.from_url(settings.redis_url, decode_responses=True)

    @classmethod
    async def disconnect(cls) -> None:
        if _redis:
            await _redis.aclose()

    @classmethod
    def _client(cls) -> aioredis.Redis:
        if _redis is None:
            raise RuntimeError("Redis not connected")
        return _redis

    @classmethod
    async def get(cls, key: str) -> dict | None:
        raw = await cls._client().get(key)
        if raw:
            logger.debug("Cache hit: %s", key)
            return json.loads(raw)
        return None

    @classmethod
    async def set(cls, key: str, value: dict) -> None:
        settings = get_settings()
        await cls._client().setex(key, settings.cache_ttl_seconds, json.dumps(value))
        logger.debug("Cache set: %s", key)

    @classmethod
    async def get_result(cls, task_id: str) -> dict | None:
        return await cls.get(f"result:{task_id}")

    @classmethod
    async def set_result(cls, task_id: str, result: dict) -> None:
        await cls.set(f"result:{task_id}", result)


def hash_document(content: bytes | str) -> str:
    if isinstance(content, str):
        content = content.encode()
    return hashlib.sha256(content).hexdigest()
