from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.core.db import SessionDepends
from app.domains.auth import service
from app.models.users import User

# 헤더가 없어도 쿠키로 인증할 수 있어 여기서는 거부하지 않는다
bearer = HTTPBearer(auto_error=False)
BearerCredentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]


def get_current_user(
    session: SessionDepends,
    credentials: BearerCredentials,
    access_token: Annotated[str | None, Cookie()] = None,
) -> User:
    """로그인이 필요한 API에서 사용한다. 앱은 Bearer 헤더, 웹은 쿠키를 보낸다."""
    # Bearer 헤더가 있으면 쿠키는 보지 않는다. CSRF 검사를 건너뛴 요청일 수 있다
    token = credentials.credentials if credentials else access_token
    claims = service.decode_access_token(token) if token else None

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
