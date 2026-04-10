from datetime import timedelta, datetime, timezone
from uuid import uuid4

from jose import jwt, JWTError
from pydantic import ValidationError

from app.application.auth.exceptions import InvalidTokenError
from app.application.auth.schemas import TokenType, TokenPayload, UserRole
from app.infrastructure.config.settings import get_settings


class TokenProvider:
    """Создает, декодирует и валидирует JWT токены доступа и обновления."""

    def __init__(self) -> None:
        self._settings = get_settings()


    def create_access_token(self, user_id: int, role: UserRole) -> str:
        """Создает access токен для пользователя с указанной ролью."""
        return self._encode_token(
            user_id=user_id,
            role=role,
            token_type=TokenType.ACCESS,
            expires_delta=timedelta(
                minutes=self._settings.ACCESS_TOKEN_EXPIRE_MINUTES
            ),
        )

    def create_refresh_token(self, user_id: int, role: UserRole) -> str:
        """Создает refresh токен для пользователя с указанной ролью."""
        return self._encode_token(
            user_id=user_id,
            role=role,
            token_type=TokenType.REFRESH,
            expires_delta=timedelta(
                days=self._settings.REFRESH_TOKEN_EXPIRE_DAYS
            ),
        )

    def decode_token(self, token: str) -> TokenPayload:
        """Декодирует токен и возвращает его полезную нагрузку."""
        try:
            payload = jwt.decode(
                token,
                self._settings.JWT_SECRET_KEY,
                algorithms=[self._settings.JWT_HASH_ALGORITHM],
            )
        except JWTError as exc:
            raise InvalidTokenError("Invalid token") from exc

        try:
            return TokenPayload.model_validate(payload)
        except ValidationError as exc:
            raise InvalidTokenError("Invalid token payload") from exc

    @staticmethod
    def get_ttl_seconds(payload: TokenPayload) -> int:
        """Возвращает оставшееся время жизни токена в секундах."""
        ttl = int(payload.exp - datetime.now(timezone.utc).timestamp())
        return max(ttl, 0)

    def _encode_token(
        self,
        user_id: int,
        role: UserRole,
        token_type: TokenType,
        expires_delta: timedelta,
    ) -> str:
        expire_at = datetime.now(timezone.utc) + expires_delta

        payload = TokenPayload(
            sub=str(user_id),
            role=role,
            type=token_type,
            jti=str(uuid4()),
            exp=int(expire_at.timestamp()),
        )

        return jwt.encode(
            payload.model_dump(mode="json"),
            self._settings.JWT_SECRET_KEY,
            algorithm=self._settings.JWT_HASH_ALGORITHM,
        )