"""Redis 缓存操作"""

import json
from typing import Optional
import redis.asyncio as aioredis
from app.config import get_settings

settings = get_settings()


async def get_redis() -> aioredis.Redis:
    return aioredis.from_url(settings.REDIS_URL, decode_responses=True)


class CacheRepository:
    """Redis 缓存封装"""

    def __init__(self, redis: aioredis.Redis):
        self.redis = redis

    async def get(self, key: str) -> Optional[str]:
        return await self.redis.get(key)

    async def get_json(self, key: str) -> Optional[dict]:
        data = await self.redis.get(key)
        if data:
            return json.loads(data)
        return None

    async def set(self, key: str, value: str, ttl: int = 300) -> None:
        await self.redis.set(key, value, ex=ttl)

    async def set_json(self, key: str, value: dict, ttl: int = 300) -> None:
        await self.redis.set(key, json.dumps(value, ensure_ascii=False), ex=ttl)

    async def delete(self, key: str) -> None:
        await self.redis.delete(key)

    async def exists(self, key: str) -> bool:
        return await self.redis.exists(key) > 0

    async def incr(self, key: str, ttl: int = 60) -> int:
        """自增计数，用于限流"""
        count = await self.redis.incr(key)
        if count == 1:
            await self.redis.expire(key, ttl)
        return count
