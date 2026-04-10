from redis.asyncio import Redis

from app.application.auth.exceptions import TokenExpiredError
from app.application.auth.schemas import TokenPayload
from app.infrastructure.redis.client import get_redis_client
from app.infrastructure.security.jwt import TokenProvider


class RedisRefreshTokenStore:
    """Управляет хранением и отзывом refresh токенов в Redis."""

    def __init__(
            self,
            redis_client: Redis | None = None,
            token_provider: TokenProvider | None = None,
    ) -> None:
        self.redis = redis_client or get_redis_client()
        self.token_provider = token_provider or TokenProvider()

    async def store_refresh_token(self, payload: TokenPayload) -> None:
        """Сохраняет активный refresh токен и связывает его с пользователем."""
        ttl = self.token_provider.get_ttl_seconds(payload)
        if ttl <= 0:
            raise TokenExpiredError("Token already expired")

        jti = payload.jti
        user_id = payload.sub

        await self.redis.setex(self._refresh_key(jti), ttl, user_id)
        await self.redis.sadd(self._user_tokens_key(user_id), jti)

    async def is_refresh_token_active(self, jti: str) -> bool:
        """Проверяет, активен ли refresh токен."""
        return await self.redis.exists(self._refresh_key(jti)) == 1

    async def revoke_refresh_token(self, jti: str, user_id: str) -> None:
        """Отзывает конкретный refresh токен пользователя."""
        await self.redis.delete(self._refresh_key(jti))
        await self.redis.srem(self._user_tokens_key(user_id), jti)

    async def revoke_all_refresh_tokens(self, user_id: str) -> None:
        """Отзывает все refresh токены пользователя."""
        tokens_key = self._user_tokens_key(user_id)
        jtis = await self.redis.smembers(tokens_key)

        if jtis:
            keys = [self._refresh_key(jti) for jti in jtis]
            await self.redis.delete(*keys)

        await self.redis.delete(tokens_key)

    @staticmethod
    def _refresh_key(jti: str) -> str:
        return f"refresh_token:{jti}"

    @staticmethod
    def _user_tokens_key(user_id: str) -> str:
        return f"user_refresh_tokens:{user_id}"
