from functools import lru_cache

from redis.asyncio import Redis

from app.infrastructure.config.settings import get_settings


class RedisClient:
    def __init__(self) -> None:
        self._client: Redis | None = None

    def get_client(self) -> Redis:
        if self._client is None:
            settings = get_settings()
            self._client = Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                decode_responses=True,
            )
        return self._client


@lru_cache
def get_redis_client() -> Redis:
    return RedisClient().get_client()