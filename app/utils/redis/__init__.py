import redis.asyncio as redis
from core.config import get_config
from contextlib import asynccontextmanager

config = get_config()

class RedisClient:
    def __init__(self):
        self.redis = None

    async def connect(self):
        self.redis = redis.from_url(
            config.redis_url,
            encoding="utf-8",
            decode_responses=True
        )

    async def disconnect(self):
        if self.redis:
            await self.redis.close()

    async def get(self, key: str) -> str:
        return await self.redis.get(key)

    async def set(self, key: str, value: str, expire: int = None) -> bool:
        if expire is None:
            expire = config.redis_cache_expiration
        return await self.redis.set(key, value, ex=expire)

    async def delete(self, key: str) -> bool:
        return await self.redis.delete(key)

# Singleton instance
redis_client = RedisClient()

@asynccontextmanager
async def get_redis():
    try:
        await redis_client.connect()
        yield redis_client
    finally:
        await redis_client.disconnect()