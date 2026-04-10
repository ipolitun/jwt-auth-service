from contextlib import asynccontextmanager
from multiprocessing import AuthenticationError

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.api.routers.auth import router as auth_router
from app.api.routers.content import router as content_router
from app.application.auth.exceptions import InvalidTokenError, TokenReuseError, TokenExpiredError
from app.infrastructure.db.seed import seed


@asynccontextmanager
async def lifespan(app):
    await seed()
    yield


app = FastAPI(
    title="JWT Auth Service",
    version="1.0.0",
    description="Authentication and authorization service with JWT, Redis blacklist/whitelist logic, and role-based content access.",
    lifespan=lifespan
)

app.include_router(auth_router, prefix="/auth", tags=["Auth"])
app.include_router(content_router, prefix="/content", tags=["Content"])


@app.exception_handler(AuthenticationError)
async def authentication_error_handler(request: Request, exc: AuthenticationError):
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={"detail": str(exc)},
    )


@app.exception_handler(InvalidTokenError)
async def invalid_token_error_handler(request: Request, exc: InvalidTokenError):
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={"detail": str(exc)},
    )


@app.exception_handler(TokenExpiredError)
async def token_expired_handler(request: Request, exc: TokenExpiredError):
    return JSONResponse(
        status_code=401,
        content={"detail": str(exc)},
    )


@app.exception_handler(TokenReuseError)
async def token_reuse_error_handler(request: Request, exc: TokenReuseError):
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={"detail": str(exc)},
    )
