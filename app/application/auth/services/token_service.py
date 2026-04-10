import logging

from app.application.auth.exceptions import InvalidTokenError, TokenReuseError
from app.application.auth.schemas import TokenPairResponse, TokenPayload, TokenType, UserRole
from app.infrastructure.redis.blacklist_store import RedisBlacklistStore
from app.infrastructure.redis.refresh_token_store import RedisRefreshTokenStore
from app.infrastructure.security.jwt import TokenProvider

logger = logging.getLogger(__name__)


class TokenService:
    """Управляет выдачей, обновлением и отзывом access/refresh токенов."""

    def __init__(
            self,
            token_provider: TokenProvider,
            refresh_token_store: RedisRefreshTokenStore,
            blacklist_store: RedisBlacklistStore,
    ) -> None:
        self._token_provider = token_provider
        self._refresh_token_store = refresh_token_store
        self._blacklist_store = blacklist_store

    async def issue_token_pair(
            self,
            user_id: int,
            role: UserRole,
    ) -> TokenPairResponse:
        """Создает пару access/refresh токенов и сохраняет refresh токен в хранилище."""

        access_token = self._token_provider.create_access_token(
            user_id=user_id,
            role=role,
        )
        refresh_token = self._token_provider.create_refresh_token(
            user_id=user_id,
            role=role,
        )

        refresh_payload = self._token_provider.decode_token(refresh_token)
        await self._refresh_token_store.store_refresh_token(refresh_payload)

        logger.info("Issued token pair for user_id=%s", user_id)

        return TokenPairResponse(
            access_token=access_token,
            refresh_token=refresh_token,
        )

    async def refresh(self, refresh_token: str) -> TokenPairResponse:
        """Обновляет пару токенов по refresh токену и инвалидирует использованный refresh."""
        payload = self._token_provider.decode_token(refresh_token)
        self._ensure_token_type(payload, TokenType.REFRESH)

        if not await self._is_refresh_token_active(payload):
            logger.warning("Refresh token reuse detected for user_id=%s", payload.sub)
            await self._refresh_token_store.revoke_all_refresh_tokens(payload.sub)
            raise TokenReuseError("Refresh token reuse detected")

        await self._refresh_token_store.revoke_refresh_token(
            jti=payload.jti,
            user_id=payload.sub,
        )

        logger.info("Refreshed token pair for user_id=%s", payload.sub)

        return await self.issue_token_pair(
            user_id=int(payload.sub),
            role=payload.role,
        )

    async def logout(
            self,
            access_token: str,
            refresh_token: str | None = None,
    ) -> None:
        """Завершает текущую сессию, отзывает access токен и при наличии refresh токен."""
        access_payload = self._token_provider.decode_token(access_token)
        self._ensure_token_type(access_payload, TokenType.ACCESS)

        await self._blacklist_store.blacklist_token(access_payload)

        if not refresh_token:
            logger.info("Logout completed for user_id=%s", access_payload.sub)
            return

        refresh_payload = self._token_provider.decode_token(refresh_token)
        self._ensure_token_type(refresh_payload, TokenType.REFRESH)

        await self._refresh_token_store.revoke_refresh_token(
            jti=refresh_payload.jti,
            user_id=refresh_payload.sub,
        )
        logger.info("Logout completed for user_id=%s", access_payload.sub)

    async def logout_all(self, access_token: str) -> None:
        """Завершает все сессии пользователя и отзывает все refresh токены."""
        access_payload = self._token_provider.decode_token(access_token)
        self._ensure_token_type(access_payload, TokenType.ACCESS)

        await self._blacklist_store.blacklist_token(access_payload)
        await self._refresh_token_store.revoke_all_refresh_tokens(access_payload.sub)

        logger.info("Logout all completed for user_id=%s", access_payload.sub)

    async def _is_refresh_token_active(self, payload: TokenPayload) -> bool:
        return await self._refresh_token_store.is_refresh_token_active(payload.jti)

    @staticmethod
    def _ensure_token_type(payload: TokenPayload, expected_type: TokenType) -> None:
        if payload.type != expected_type:
            raise InvalidTokenError("Invalid token type")
