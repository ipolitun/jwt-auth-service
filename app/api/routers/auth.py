from fastapi import APIRouter, status

from app.api.dependencies import AuthenticatorDep, TokenServiceDep, CredentialsDep
from app.application.auth.schemas import TokenPairResponse, LoginRequest, RefreshTokenRequest, LogoutRequest

router = APIRouter()


@router.post("/login", response_model=TokenPairResponse)
async def login_endpoint(
        data: LoginRequest,
        authenticator: AuthenticatorDep,
        token_service: TokenServiceDep,
) -> TokenPairResponse:
    user = await authenticator.authenticate_user(data.email, data.password)

    return await token_service.issue_token_pair(
        user_id=user.id,
        role=user.role,
    )


@router.post("/refresh", response_model=TokenPairResponse)
async def refresh_endpoint(
        data: RefreshTokenRequest,
        token_service: TokenServiceDep,
) -> TokenPairResponse:
    return await token_service.refresh(refresh_token=data.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout_endpoint(
        data: LogoutRequest,
        token_service: TokenServiceDep,
        credentials: CredentialsDep,
) -> None:
    await token_service.logout(
        access_token=credentials.credentials,
        refresh_token=data.refresh_token,
    )


@router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
async def logout_all_endpoint(
        token_service: TokenServiceDep,
        credentials: CredentialsDep,
) -> None:
    await token_service.logout_all(credentials.credentials)
