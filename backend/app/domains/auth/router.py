from typing import Annotated

from fastapi import APIRouter, Cookie, HTTPException, Response, status

from app.core.db import SessionDepends
from app.domains.auth import service
from app.domains.auth.cookies import delete_auth_cookies, set_auth_cookies
from app.domains.auth.dependencies import ClientIp, CurrentUser
from app.domains.auth.exceptions import (
    EmailAlreadyExistsError,
    InvalidRefreshTokenError,
    TooManyLoginAttemptsError,
)
from app.domains.auth.schemas import LoginRequest, SignupRequest, SignUpResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(
    body: SignupRequest, session: SessionDepends, response: Response
) -> SignUpResponse:
    try:
        user = service.signup(session, body)
    except EmailAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="이미 존재하는 이메일입니다."
        ) from None

    # 가입하면 바로 로그인 상태가 된다
    set_auth_cookies(response, service.issue_tokens(session, user))

    return SignUpResponse.model_validate(user, from_attributes=True)


@router.post("/login", status_code=status.HTTP_204_NO_CONTENT)
def login(
    body: LoginRequest, session: SessionDepends, ip: ClientIp, response: Response
) -> None:
    try:
        user = service.authenticate(session, body, ip)
    except TooManyLoginAttemptsError:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="로그인 시도가 너무 많습니다. 잠시 후 다시 시도해주세요.",
        ) from None

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="이메일 또는 비밀번호를 확인해주세요.",
        )

    set_auth_cookies(response, service.issue_tokens(session, user))


@router.post("/refresh", status_code=status.HTTP_204_NO_CONTENT)
def refresh(
    session: SessionDepends,
    response: Response,
    refresh_token: Annotated[str | None, Cookie()] = None,
) -> None:
    try:
        if refresh_token is None:
            raise InvalidRefreshTokenError
        tokens = service.refresh(session, refresh_token)
    except InvalidRefreshTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="다시 로그인해주세요."
        ) from None

    set_auth_cookies(response, tokens)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    session: SessionDepends,
    response: Response,
    access_token: Annotated[str | None, Cookie()] = None,
    refresh_token: Annotated[str | None, Cookie()] = None,
) -> None:
    service.logout(session, access_token, refresh_token)
    delete_auth_cookies(response)


@router.get("/me")
def me(user: CurrentUser) -> SignUpResponse:
    return SignUpResponse.model_validate(user, from_attributes=True)
