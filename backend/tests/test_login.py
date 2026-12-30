from datetime import timedelta
from uuid import UUID

import jwt
import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlmodel import Session, delete, select

from app.core.config import settings
from app.domains.auth.service import hash_refresh_token
from app.models.refresh_tokens import RefreshToken
from app.models.users import User
from app.utils.datetime_utils import utc_now

EMAIL = "user@example.com"
PASSWORD = "test-password"


@pytest.fixture(autouse=True)
def registered_user(client: TestClient, session: Session) -> None:
    body = {"email": EMAIL, "password": PASSWORD, "name": "홍길동"}
    assert client.post("/api/v1/auth/signup", json=body).status_code == 201
    # 가입하면서 생긴 로그인은 지우고 시작한다
    session.exec(delete(RefreshToken))
    session.commit()
    client.cookies.clear()


def login(client: TestClient, email: str = EMAIL, password: str = PASSWORD) -> Response:
    body = {"email": email, "password": password}
    return client.post("/api/v1/auth/login", json=body)


def find_tokens(session: Session) -> list[RefreshToken]:
    return list(session.exec(select(RefreshToken)).all())


def test_login_issues_tokens(client: TestClient, session: Session) -> None:
    response = login(client)

    assert response.status_code == 204
    user = session.exec(select(User)).one()
    [token] = find_tokens(session)
    assert token.user_id == user.id
    assert token.token_hash == hash_refresh_token(response.cookies["refresh_token"])
    assert token.expires_at - token.created_at == timedelta(days=14)

    claims = jwt.decode(
        response.cookies["access_token"],
        settings.jwt_secret.get_secret_value(),
        algorithms=["HS256"],
        options={"require": ["sub", "sid", "exp"]},
    )
    assert claims["sub"] == str(user.id)
    assert UUID(claims["sid"]) == token.session_id
    assert claims["exp"] - claims["iat"] == 15 * 60


def test_login_sets_secure_cookies(client: TestClient) -> None:
    response = login(client)

    access, refresh = response.headers.get_list("set-cookie")
    for cookie in (access, refresh):
        assert "HttpOnly" in cookie
        assert "Secure" in cookie
        assert "SameSite=lax" in cookie
    assert "Path=/;" in access
    assert "Max-Age=900;" in access
    assert "Path=/api/v1/auth;" in refresh
    assert "Max-Age=1209599;" in refresh or "Max-Age=1209600;" in refresh


def test_login_ignores_email_case(client: TestClient) -> None:
    assert login(client, email="User@Example.COM").status_code == 204


@pytest.mark.parametrize(
    ("email", "password"),
    [(EMAIL, "wrong-password"), ("nobody@example.com", PASSWORD)],
)
def test_login_rejects_wrong_credentials(
    client: TestClient, session: Session, email: str, password: str
) -> None:
    response = login(client, email=email, password=password)

    assert response.status_code == 401
    assert response.json() == {"detail": "이메일 또는 비밀번호를 확인해주세요."}
    assert "set-cookie" not in response.headers
    assert find_tokens(session) == []


def test_login_deletes_only_expired_tokens(
    client: TestClient, session: Session
) -> None:
    login(client)
    [expired] = find_tokens(session)
    expired.expires_at = utc_now() - timedelta(seconds=1)
    expired_id = expired.id
    session.commit()

    login(client)
    login(client)

    tokens = find_tokens(session)
    assert len(tokens) == 2
    assert expired_id not in {token.id for token in tokens}
