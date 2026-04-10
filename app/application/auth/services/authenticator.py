import logging

from app.application.auth.exceptions import AuthenticationError
from app.infrastructure.db.models import User
from app.infrastructure.db.repositories.user import UserRepository
from app.infrastructure.security.password import verify_password

logger = logging.getLogger(__name__)


class Authenticator:
    """Проверяет учетные данные пользователя и возвращает аутентифицированного пользователя."""

    def __init__(self, user_repository: UserRepository) -> None:
        self._user_repository = user_repository

    async def authenticate_user(self, email: str, password: str) -> User:
        """Аутентифицирует пользователя по email и паролю."""
        user = await self._user_repository.get_by_email(email)
        if user is None:
            logger.info("Authentication failed: user not found for email=%s", email)
            raise AuthenticationError("Invalid email or password")

        if not verify_password(password, user.password_hash):
            logger.info(
                "Authentication failed: invalid password for user_id=%s email=%s",
                user.id,
                user.email,
            )
            raise AuthenticationError("Invalid email or password")

        logger.info(
            "Authentication succeeded for user_id=%s email=%s",
            user.id,
            user.email,
        )
        return user
