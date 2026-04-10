from redis.asyncio import Redis

from app.application.auth.schemas import TokenPayload
from app.infrastructure.redis.client import get_redis_client
from app.infrastructure.security.jwt import TokenProvider


class RedisBlacklistStore:
    """Хранит отозванные access токены в Redis и проверяет их статус."""

    def __init__(
            self,
            redis_client: Redis | None = None,
            token_provider: TokenProvider | None = None,
    ) -> None:
        self.redis = redis_client or get_redis_client()
        self.token_provider = token_provider or TokenProvider()

    async def blacklist_token(self, payload: TokenPayload) -> None:
        """Добавляет токен в blacklist на оставшееся время его жизни."""
        ttl = self.token_provider.get_ttl_seconds(payload)
        if ttl <= 0:
            return

        await self.redis.setex(self._blacklist_key(payload.jti), ttl, "1")

    async def is_blacklisted(self, jti: str) -> bool:
        """Проверяет, был ли токен отозван."""
        return await self.redis.exists(self._blacklist_key(jti)) == 1

    @staticmethod
    def _blacklist_key(jti: str) -> str:
        return f"blacklist:{jti}"
