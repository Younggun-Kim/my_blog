import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID, uuid7

import jwt
from pwdlib import PasswordHash
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, delete, func, select, update

from app.core.config import settings
from app.domains.auth.exceptions import (
    EmailAlreadyExistsError,
    InvalidRefreshTokenError,
    TooManyLoginAttemptsError,
)
from app.domains.auth.schemas import LoginRequest, SignupRequest
from app.models.login_attempts import LoginAttempt
from app.models.refresh_tokens import RefreshToken
from app.models.users import User
from app.utils.datetime_utils import utc_now

ACCESS_TOKEN_TTL = timedelta(minutes=15)
REFRESH_TOKEN_TTL = timedelta(days=14)
JWT_ALGORITHM = "HS256"
# 교체한 리프레시 토큰이 이 시간 안에 다시 오면 동시 요청으로 본다
ROTATION_GRACE = timedelta(seconds=10)

LOGIN_ATTEMPT_WINDOW = timedelta(minutes=15)
MAX_ATTEMPTS_PER_EMAIL = 5
MAX_ATTEMPTS_PER_IP = 20

# recommended()는 Argon2id를 사용한다
password_hash = PasswordHash.recommended()
DUMMY_HASH = password_hash.hash(secrets.token_urlsafe(16))


def signup(session: Session, body: SignupRequest) -> User:
    try:
        if session.exec(select(User).where(User.email == body.email)).first():
            raise EmailAlreadyExistsError

        user = User(
            email=body.email,
            name=body.name,
            password_hash=password_hash.hash(body.password.get_secret_value()),
        )
        session.add(user)
        session.commit()

        return user
    except IntegrityError as error:
        # 위의 조회 뒤에 같은 이메일이 먼저 저장된 경우
        session.rollback()
        raise EmailAlreadyExistsError from error


def authenticate(session: Session, body: LoginRequest, ip: str) -> User | None:
    """실패하면 시도를 기록하고 None을 돌려준다. 제한을 넘으면 검증하지 않는다."""
    # 동시에 보낸 요청이 모두 제한을 통과하지 못하도록, 커밋할 때까지 한 줄로 세운다
    lock(session, f"login-ip:{ip}")
    lock(session, f"login-email:{body.email}")
    check_login_attempts(session, body.email, ip)

    user = session.exec(select(User).where(User.email == body.email)).first()
    # 없는 이메일이어도 검증을 건너뛰지 않는다. 응답 시간으로 가입 여부가 드러난다
    hashed = user.password_hash if user else DUMMY_HASH

    if not password_hash.verify(body.password.get_secret_value(), hashed) or not user:
        session.add(LoginAttempt(email=body.email, ip=ip))
        session.commit()
        return None

    session.exec(delete(LoginAttempt).where(col(LoginAttempt.email) == body.email))
    session.commit()

    return user


def lock(session: Session, key: str) -> None:
    """트랜잭션이 끝나면 풀리는 PostgreSQL advisory lock."""
    session.exec(select(func.pg_advisory_xact_lock(func.hashtextextended(key, 0))))


def check_login_attempts(session: Session, email: str, ip: str) -> None:
    session.exec(
        delete(LoginAttempt).where(
            col(LoginAttempt.attempted_at) <= utc_now() - LOGIN_ATTEMPT_WINDOW
        )
    )
    count = select(func.count()).select_from(LoginAttempt)
    by_email = session.exec(count.where(LoginAttempt.email == email)).one()
    by_ip = session.exec(count.where(LoginAttempt.ip == ip)).one()

    if by_email >= MAX_ATTEMPTS_PER_EMAIL or by_ip >= MAX_ATTEMPTS_PER_IP:
        # 잠금을 바로 푼다
        session.commit()
        raise TooManyLoginAttemptsError


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_access_token(user_id: UUID, session_id: UUID, now: datetime) -> str:
    payload = {
        "sub": str(user_id),
        "sid": str(session_id),
        "iat": now,
        "exp": now + ACCESS_TOKEN_TTL,
    }
    return jwt.encode(
        payload, settings.jwt_secret.get_secret_value(), algorithm=JWT_ALGORITHM
    )


def decode_access_token(token: str) -> tuple[UUID, UUID] | None:
    """유효하면 (user_id, session_id)를 돌려준다."""
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "sid", "exp"]},
        )
        return UUID(claims["sub"]), UUID(claims["sid"])
    except jwt.InvalidTokenError, ValueError:
        return None


@dataclass
class Tokens:
    access_token: str
    # None이면 리프레시 쿠키를 바꾸지 않는다
    refresh_token: str | None
    refresh_expires_at: datetime


def add_refresh_token(
    session: Session,
    user_id: UUID,
    session_id: UUID,
    now: datetime,
    expires_at: datetime,
) -> str:
    token = secrets.token_urlsafe(32)
    session.add(
        RefreshToken(
            user_id=user_id,
            session_id=session_id,
            token_hash=hash_refresh_token(token),
            created_at=now,
            expires_at=expires_at,
        )
    )
    return token


def issue_tokens(session: Session, user: User) -> Tokens:
    """새 로그인을 만든다."""
    now = utc_now()
    session_id = uuid7()
    expires_at = now + REFRESH_TOKEN_TTL

    session.exec(
        delete(RefreshToken).where(
            col(RefreshToken.user_id) == user.id,
            col(RefreshToken.expires_at) <= now,
        )
    )
    tokens = Tokens(
        access_token=create_access_token(user.id, session_id, now),
        refresh_token=add_refresh_token(session, user.id, session_id, now, expires_at),
        refresh_expires_at=expires_at,
    )
    session.commit()

    return tokens


def is_session_active(session: Session, session_id: UUID) -> bool:
    """로그인의 행이 있고 폐기된 행이 하나도 없어야 한다."""
    revoked = session.exec(
        select(RefreshToken.revoked_at).where(RefreshToken.session_id == session_id)
    ).all()
    return bool(revoked) and all(value is None for value in revoked)


def find_refresh_token(session: Session, token: str) -> RefreshToken | None:
    return session.exec(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(token))
    ).first()


def revoke_session(session: Session, session_id: UUID) -> None:
    session.exec(
        update(RefreshToken)
        .where(
            col(RefreshToken.session_id) == session_id,
            col(RefreshToken.revoked_at).is_(None),
        )
        .values(revoked_at=utc_now())
    )
    session.commit()


def refresh(session: Session, token: str) -> Tokens:
    """리프레시 토큰을 교체한다. 만료 시각은 늘리지 않는다."""
    # 같은 토큰으로 동시에 교체하지 않도록 행을 잠근다
    row = session.exec(
        select(RefreshToken)
        .where(RefreshToken.token_hash == hash_refresh_token(token))
        .with_for_update()
    ).first()
    now = utc_now()

    if (
        row is None
        or row.expires_at <= now
        or not is_session_active(session, row.session_id)
    ):
        raise InvalidRefreshTokenError

    access_token = create_access_token(row.user_id, row.session_id, now)

    if row.rotated_at is None:
        row.rotated_at = now
        new_token = add_refresh_token(
            session, row.user_id, row.session_id, now, row.expires_at
        )
    elif now - row.rotated_at <= ROTATION_GRACE:
        new_token = None
    else:
        # 이미 교체한 토큰이 뒤늦게 다시 왔다. 탈취로 보고 로그인 전체를 폐기한다
        revoke_session(session, row.session_id)
        raise InvalidRefreshTokenError

    tokens = Tokens(access_token, new_token, row.expires_at)
    session.commit()

    return tokens


def logout(
    session: Session, access_token: str | None, refresh_token: str | None
) -> None:
    if refresh_token and (row := find_refresh_token(session, refresh_token)):
        revoke_session(session, row.session_id)
    if access_token and (claims := decode_access_token(access_token)):
        revoke_session(session, claims[1])
