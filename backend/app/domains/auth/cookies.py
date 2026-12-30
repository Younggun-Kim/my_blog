from fastapi import Response

from app.core.config import settings
from app.domains.auth.service import ACCESS_TOKEN_TTL, Tokens
from app.utils.datetime_utils import utc_now

ACCESS_COOKIE = "access_token"
REFRESH_COOKIE = "refresh_token"
# 리프레시 토큰은 인증 API에만 보낸다
REFRESH_COOKIE_PATH = "/api/v1/auth"


def set_auth_cookies(response: Response, tokens: Tokens) -> None:
    response.set_cookie(
        ACCESS_COOKIE,
        tokens.access_token,
        max_age=int(ACCESS_TOKEN_TTL.total_seconds()),
        domain=settings.cookie_domain,
        httponly=True,
        secure=True,
        samesite="lax",
    )
    if tokens.refresh_token is None:
        return

    response.set_cookie(
        REFRESH_COOKIE,
        tokens.refresh_token,
        # 교체해도 로그인 시각부터 14일까지만 유지한다
        max_age=int((tokens.refresh_expires_at - utc_now()).total_seconds()),
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=True,
        samesite="lax",
    )


def delete_auth_cookies(response: Response) -> None:
    response.delete_cookie(
        ACCESS_COOKIE,
        domain=settings.cookie_domain,
        httponly=True,
        secure=True,
        samesite="lax",
    )
    response.delete_cookie(
        REFRESH_COOKIE,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=True,
        samesite="lax",
    )
