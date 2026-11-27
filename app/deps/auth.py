from fastapi import Cookie, Depends

from app.core.security import decode_access_token
from app.core.settings import settings
from app.deps.repositories import get_user_repository
from app.enums import UserRole
from app.exceptions import ConsentRequiredException, ForbiddenException, UnauthorizedException
from app.models import User
from app.repositories import UserRepository


async def get_current_user(
    access_token: str | None = Cookie(default=None, alias=settings.AUTH_COOKIE_NAME),
    users: UserRepository = Depends(get_user_repository),
) -> User:
    if not access_token:
        raise UnauthorizedException("Not authenticated")
    try:
        payload = decode_access_token(access_token)
        user_id = int(payload["sub"])
    except Exception:
        raise UnauthorizedException("Invalid token")
    user = await users.get_one(user_id)
    if user is None:
        raise UnauthorizedException("User not found")
    return user


async def require_dean(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.DEAN:
        raise ForbiddenException("Dean only")
    return user


async def require_student(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.STUDENT or user.student_id is None:
        raise ForbiddenException("Student only")
    if user.consent_given_at is None:
        raise ConsentRequiredException()
    return user
