from collections.abc import Awaitable, Callable

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse

from app.core.config import settings

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


async def verify_origin(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """상태를 바꾸는 요청은 허용한 Origin에서 온 것만 처리한다 (CSRF 방어)."""
    if request.method not in SAFE_METHODS:
        origin = request.headers.get("origin")
        # API 자신의 화면(/docs)에서 보낸 요청은 허용한다
        own_origin = f"{request.url.scheme}://{request.url.netloc}"

        if origin != own_origin and origin not in settings.cors_origins:
            return JSONResponse(
                {"detail": "허용하지 않은 요청 출처입니다."},
                status_code=status.HTTP_403_FORBIDDEN,
            )

    return await call_next(request)
