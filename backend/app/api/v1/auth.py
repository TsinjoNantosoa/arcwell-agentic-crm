from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import UserDep
from app.core.config import get_settings
from app.core.exceptions import UnauthorizedError
from app.core.rate_limit import enforce_rate_limit
from app.core.security import create_access_token, fingerprint_token, generate_refresh_token, verify_password
from app.db.session import get_session
from app.models.entities import RefreshToken, User
from app.schemas.common import LoginInput, LoginOutput, UserOutput

router = APIRouter(tags=["Auth"])


def user_output(user: User | UserDep) -> UserOutput:
    return UserOutput(id=user.id, name=user.name, email=user.email, role=user.role)  # type: ignore[arg-type]


async def issue_session(user: User, response: Response, session: AsyncSession) -> LoginOutput:
    settings = get_settings()
    access_token, expires_in = create_access_token(user.id, user.organization_id, user.role)
    raw_refresh, refresh_hash = generate_refresh_token()
    session.add(RefreshToken(user_id=user.id, token_hash=refresh_hash, expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_days)))
    await session.commit()
    response.set_cookie("arcwell_refresh", raw_refresh, httponly=True, secure=settings.app_env == "production", samesite="lax", max_age=settings.refresh_token_days * 86400, path=f"{settings.api_prefix}/auth")
    return LoginOutput(user=user_output(user), access_token=access_token, expires_in=expires_in)


@router.post("/auth/login", response_model=LoginOutput)
async def login(payload: LoginInput, request: Request, response: Response, session: Annotated[AsyncSession, Depends(get_session)]) -> LoginOutput:
    await enforce_rate_limit(request, bucket="login", limit=10, window_seconds=60)
    user = await session.scalar(select(User).where(User.email == payload.email.lower(), User.is_active.is_(True)))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise UnauthorizedError("INVALID_CREDENTIALS", "Invalid email or password")
    user.last_login_at = datetime.now(UTC)
    return await issue_session(user, response, session)


@router.post("/auth/refresh", response_model=LoginOutput)
async def refresh(response: Response, session: Annotated[AsyncSession, Depends(get_session)], arcwell_refresh: Annotated[str | None, Cookie()] = None) -> LoginOutput:
    if not arcwell_refresh:
        raise UnauthorizedError("REFRESH_REQUIRED", "Refresh cookie is missing")
    token = await session.scalar(select(RefreshToken).where(RefreshToken.token_hash == fingerprint_token(arcwell_refresh), RefreshToken.revoked_at.is_(None)))
    if token is None or token.expires_at.replace(tzinfo=UTC) <= datetime.now(UTC):
        raise UnauthorizedError("REFRESH_REVOKED", "Refresh token is invalid, expired, or revoked")
    user = await session.scalar(select(User).where(User.id == token.user_id, User.is_active.is_(True)))
    if user is None:
        raise UnauthorizedError()
    token.revoked_at = datetime.now(UTC)
    result = await issue_session(user, response, session)
    replacement = await session.scalar(select(RefreshToken).where(RefreshToken.user_id == user.id).order_by(RefreshToken.created_at.desc()))
    token.replaced_by_id = replacement.id if replacement else None
    await session.commit()
    return result


@router.post("/auth/logout", status_code=204)
async def logout(response: Response, session: Annotated[AsyncSession, Depends(get_session)], arcwell_refresh: Annotated[str | None, Cookie()] = None) -> None:
    if arcwell_refresh:
        token = await session.scalar(select(RefreshToken).where(RefreshToken.token_hash == fingerprint_token(arcwell_refresh)))
        if token and token.revoked_at is None:
            token.revoked_at = datetime.now(UTC)
            await session.commit()
    response.delete_cookie("arcwell_refresh", path=f"{get_settings().api_prefix}/auth")


@router.get("/me", response_model=UserOutput)
async def me(user: UserDep) -> UserOutput:
    return UserOutput(id=user.id, name=user.name, email=user.email, role=user.role)  # type: ignore[arg-type]
