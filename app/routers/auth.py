from fastapi import APIRouter, Depends, Response

from app.core.settings import settings
from app.deps.auth import get_current_user
from app.deps.services import get_auth_service
from app.models import User
from app.schemas.auth_schema import AcceptInviteRequest, CurrentUser, InviteInfo, LoginRequest
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        settings.AUTH_COOKIE_NAME,
        token,
        httponly=True,
        samesite="lax",
        secure=settings.COOKIE_SECURE,
        max_age=settings.ACCESS_TOKEN_TTL_MIN * 60,
    )


@router.post("/login", response_model=CurrentUser)
async def login(body: LoginRequest, response: Response, service: AuthService = Depends(get_auth_service)):
    user, token = await service.login(body.email, body.password)
    _set_cookie(response, token)
    return user


@router.post("/logout", status_code=204)
async def logout(response: Response):
    response.delete_cookie(settings.AUTH_COOKIE_NAME)


@router.get("/me", response_model=CurrentUser)
async def me(user: User = Depends(get_current_user)):
    return user


@router.post("/consent", response_model=CurrentUser)
async def consent(user: User = Depends(get_current_user), service: AuthService = Depends(get_auth_service)):
    return await service.give_consent(user)


@router.get("/invite/{token}", response_model=InviteInfo)
async def invite_info(token: str, service: AuthService = Depends(get_auth_service)):
    return await service.invite_info(token)


@router.post("/accept-invite", response_model=CurrentUser)
async def accept_invite(
    body: AcceptInviteRequest, response: Response, service: AuthService = Depends(get_auth_service)
):
    user, token = await service.accept_invite(body)
    _set_cookie(response, token)
    return user
