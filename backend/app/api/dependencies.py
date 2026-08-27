from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import UnauthorizedError
from app.core.security import decode_access_token
from app.db.session import get_session
from app.models.entities import User

bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class CurrentUser:
    id: str
    organization_id: str
    name: str
    email: str
    role: str


async def get_current_user(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)], session: Annotated[AsyncSession, Depends(get_session)]) -> CurrentUser:
    if credentials is None:
        raise UnauthorizedError()
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.PyJWTError as exc:
        raise UnauthorizedError("INVALID_TOKEN", "Access token is invalid or expired") from exc
    user = await session.scalar(select(User).where(User.id == payload["sub"], User.organization_id == payload["org"], User.is_active.is_(True)))
    if user is None:
        raise UnauthorizedError("USER_NOT_FOUND", "Authenticated user is unavailable")
    return CurrentUser(user.id, user.organization_id, user.name, user.email, user.role)


SessionDep = Annotated[AsyncSession, Depends(get_session)]
UserDep = Annotated[CurrentUser, Depends(get_current_user)]
