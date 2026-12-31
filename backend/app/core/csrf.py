from collections.abc import Awaitable, Callable

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse

from app.core.config import settings

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
# 앱 전용 인증 API. 쿠키를 읽지도 심지도 않는다
APP_AUTH_PREFIX = "/api/v1/auth/app/"


def is_app_request(request: Request) -> bool:
    """CSRF는 브라우저가 쿠키를 자동으로 보내서 생긴다. 앱의 요청은 해당하지 않는다."""
    if request.url.path.startswith(APP_AUTH_PREFIX):
        return True

    # 다른 출처의 화면은 CORS 허용 없이 Authorization 헤더를 붙일 수 없다
    scheme = request.headers.get("authorization", "").partition(" ")[0]
    return scheme.lower() == "bearer" and "cookie" not in request.headers


async def verify_origin(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """상태를 바꾸는 요청은 허용한 Origin에서 온 것만 처리한다 (CSRF 방어)."""
    if request.method not in SAFE_METHODS and not is_app_request(request):
        origin = request.headers.get("origin")
        # API 자신의 화면(/docs)에서 보낸 요청은 허용한다
        own_origin = f"{request.url.scheme}://{request.url.netloc}"

        if origin != own_origin and origin not in settings.cors_origins:
            return JSONResponse(
                {"detail": "허용하지 않은 요청 출처입니다."},
                status_code=status.HTTP_403_FORBIDDEN,
            )

    return await call_next(request)
