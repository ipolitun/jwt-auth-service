from fastapi import APIRouter, Depends

from app.api.dependencies import require_roles, TokenPayloadDep
from app.application.auth.schemas import TokenPayload, UserRole

router = APIRouter()


@router.get("/common")
async def get_common_content(
        payload: TokenPayload = Depends(
            require_roles(UserRole.USER, UserRole.ADMIN)
        ),
) -> dict:
    return {
        "content_type": "common",
        "message": "Common content available for user and admin",
        "user_id": payload.sub,
        "role": payload.role,
    }


@router.get("/admin")
async def get_admin_content(
        payload: TokenPayload = Depends(
            require_roles(UserRole.ADMIN)
        ),
) -> dict:
    return {
        "content_type": "admin",
        "message": "Admin-only content",
        "user_id": payload.sub,
        "role": payload.role,
    }


@router.get("/me")
async def get_me(
        payload: TokenPayloadDep,
) -> dict:
    return {
        "user_id": payload.sub,
        "role": payload.role,
        "token_type": payload.type,
    }
