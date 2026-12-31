from typing import Annotated

from fastapi import APIRouter, Cookie, HTTPException, Response, status
from sqlmodel import Session

from app.core.db import SessionDepends
from app.domains.auth import service
from app.domains.auth.cookies import delete_auth_cookies, set_auth_cookies
from app.domains.auth.dependencies import BearerCredentials, ClientIp, CurrentUser
from app.domains.auth.exceptions import (
    EmailAlreadyExistsError,
    InvalidRefreshTokenError,
    TooManyLoginAttemptsError,
)
from app.domains.auth.schemas import (
    LoginRequest,
    RefreshTokenRequest,
    SignupRequest,
    TokenResponse,
    UserResponse,
)
from app.models.users import User

router = APIRouter(prefix="/auth", tags=["auth"])


def create_user(session: Session, body: SignupRequest) -> User:
    try:
        return service.signup(session, body)
    except EmailAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="이미 존재하는 이메일입니다."
        ) from None


def verify_login(session: Session, body: LoginRequest, ip: str) -> User:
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

    return user


def rotate_tokens(session: Session, refresh_token: str | None) -> service.Tokens:
    try:
        if refresh_token is None:
            raise InvalidRefreshTokenError
        return service.refresh(session, refresh_token)
    except InvalidRefreshTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="다시 로그인해주세요."
        ) from None


def to_token_response(tokens: service.Tokens) -> TokenResponse:
    return TokenResponse(
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        expires_in=int(service.ACCESS_TOKEN_TTL.total_seconds()),
        refresh_expires_at=tokens.refresh_expires_at,
    )


@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(
    body: SignupRequest, session: SessionDepends, response: Response
) -> UserResponse:
    user = create_user(session, body)
    # 가입하면 바로 로그인 상태가 된다
    set_auth_cookies(response, service.issue_tokens(session, user))

    return UserResponse.model_validate(user, from_attributes=True)


@router.post("/login", status_code=status.HTTP_204_NO_CONTENT)
def login(
    body: LoginRequest, session: SessionDepends, ip: ClientIp, response: Response
) -> None:
    user = verify_login(session, body, ip)
    set_auth_cookies(response, service.issue_tokens(session, user))


@router.post("/refresh", status_code=status.HTTP_204_NO_CONTENT)
def refresh(
    session: SessionDepends,
    response: Response,
    refresh_token: Annotated[str | None, Cookie()] = None,
) -> None:
    set_auth_cookies(response, rotate_tokens(session, refresh_token))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    session: SessionDepends,
    response: Response,
    access_token: Annotated[str | None, Cookie()] = None,
    refresh_token: Annotated[str | None, Cookie()] = None,
) -> None:
    service.logout(session, access_token, refresh_token)
    delete_auth_cookies(response)


# 아래 /app 경로는 CSRF 검사를 하지 않는다. 쿠키를 읽거나 심으면 안 된다


@router.post("/app/signup", status_code=status.HTTP_201_CREATED)
def app_signup(body: SignupRequest, session: SessionDepends) -> TokenResponse:
    user = create_user(session, body)

    return to_token_response(service.issue_tokens(session, user))


@router.post("/app/login")
def app_login(
    body: LoginRequest, session: SessionDepends, ip: ClientIp
) -> TokenResponse:
    user = verify_login(session, body, ip)

    return to_token_response(service.issue_tokens(session, user))


@router.post("/app/refresh")
def app_refresh(body: RefreshTokenRequest, session: SessionDepends) -> TokenResponse:
    return to_token_response(rotate_tokens(session, body.refresh_token))


@router.post("/app/logout", status_code=status.HTTP_204_NO_CONTENT)
def app_logout(
    body: RefreshTokenRequest,
    session: SessionDepends,
    credentials: BearerCredentials,
) -> None:
    access_token = credentials.credentials if credentials else None
    service.logout(session, access_token, body.refresh_token)


@router.get("/me")
def me(user: CurrentUser) -> UserResponse:
    return UserResponse.model_validate(user, from_attributes=True)
