from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.auth.schemas import TokenPayload, TokenType, UserRole
from app.application.auth.services.authenticator import Authenticator
from app.application.auth.services.token_service import TokenService
from app.infrastructure.db.repositories.user import UserRepository
from app.infrastructure.db.session import get_db_session
from app.infrastructure.redis.blacklist_store import RedisBlacklistStore
from app.infrastructure.redis.client import get_redis_client
from app.infrastructure.redis.refresh_token_store import RedisRefreshTokenStore
from app.infrastructure.security.jwt import TokenProvider

bearer_scheme = HTTPBearer()

CredentialsDep = Annotated[
    HTTPAuthorizationCredentials,
    Depends(bearer_scheme),
]


def get_token_provider() -> TokenProvider:
    return TokenProvider()


def get_blacklist_store() -> RedisBlacklistStore:
    return RedisBlacklistStore(redis_client=get_redis_client())


def get_refresh_token_store() -> RedisRefreshTokenStore:
    return RedisRefreshTokenStore(redis_client=get_redis_client())


def get_user_repository(
        session: AsyncSession = Depends(get_db_session),
) -> UserRepository:
    return UserRepository(session)


def get_authenticator(
        user_repository: UserRepository = Depends(get_user_repository),
) -> Authenticator:
    return Authenticator(user_repository=user_repository)


AuthenticatorDep = Annotated[Authenticator, Depends(get_authenticator)]


def get_token_service(
        token_provider: TokenProvider = Depends(get_token_provider),
        refresh_token_store: RedisRefreshTokenStore = Depends(get_refresh_token_store),
        blacklist_store: RedisBlacklistStore = Depends(get_blacklist_store),
) -> TokenService:
    return TokenService(
        token_provider=token_provider,
        refresh_token_store=refresh_token_store,
        blacklist_store=blacklist_store,
    )


TokenServiceDep = Annotated[TokenService, Depends(get_token_service)]


async def get_current_token_payload(
        credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
        token_provider: TokenProvider = Depends(get_token_provider),
        blacklist_store: RedisBlacklistStore = Depends(get_blacklist_store),
) -> TokenPayload:
    token = credentials.credentials
    payload = token_provider.decode_token(token)

    if payload.type != TokenType.ACCESS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
        )

    if await blacklist_store.is_blacklisted(payload.jti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token revoked",
        )

    return payload


TokenPayloadDep = Annotated[TokenPayload, Depends(get_current_token_payload)]


def require_roles(*allowed_roles: UserRole):
    async def checker(
            payload: TokenPayloadDep,
    ) -> TokenPayload:
        if payload.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return payload

    return checker
