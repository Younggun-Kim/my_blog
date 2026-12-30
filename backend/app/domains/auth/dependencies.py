from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, Request, status

from app.core.config import settings
from app.core.db import SessionDepends
from app.domains.auth import service
from app.models.users import User


def get_current_user(
    session: SessionDepends, access_token: Annotated[str | None, Cookie()] = None
) -> User:
    """로그인이 필요한 API에서 사용한다."""
    claims = service.decode_access_token(access_token) if access_token else None

    if claims:
        user_id, session_id = claims
        # 로그아웃한 로그인은 토큰이 만료되기 전이어도 거부한다
        if service.is_session_active(session, session_id) and (
            user := session.get(User, user_id)
        ):
            return user

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, detail="로그인이 필요합니다."
    )


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if settings.trust_forwarded_for and forwarded:
        # ALB가 끝에 덧붙인 값만 믿는다. 앞의 값은 클라이언트가 꾸밀 수 있다
        return forwarded.split(",")[-1].strip()

    assert request.client is not None
    return request.client.host


ClientIp = Annotated[str, Depends(get_client_ip)]
