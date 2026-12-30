from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import Engine
from sqlmodel import Session, delete, select

from app.core.config import settings
from app.domains.auth import service
from app.domains.auth.exceptions import TooManyLoginAttemptsError
from app.domains.auth.schemas import LoginRequest
from app.models.login_attempts import LoginAttempt
from app.models.refresh_tokens import RefreshToken
from app.utils.datetime_utils import utc_now

EMAIL = "user@example.com"
PASSWORD = "test-password"


@pytest.fixture(autouse=True)
def signup_response(client: TestClient) -> Response:
    body = {"email": EMAIL, "password": PASSWORD, "name": "홍길동"}
    return client.post("/api/v1/auth/signup", json=body)


def login(client: TestClient, email: str = EMAIL, password: str = PASSWORD) -> Response:
    body = {"email": email, "password": password}
    return client.post("/api/v1/auth/login", json=body)


def refresh_with(client: TestClient, token: str) -> Response:
    client.cookies.clear()
    header = {"Cookie": f"refresh_token={token}"}
    return client.post("/api/v1/auth/refresh", headers=header)


def age_rotation(session: Session) -> None:
    """교체한 지 유예 시간이 지난 것처럼 만든다."""
    for row in session.exec(select(RefreshToken)).all():
        if row.rotated_at:
            row.rotated_at = utc_now() - timedelta(seconds=11)
    session.commit()


def test_signup_logs_in(client: TestClient) -> None:
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 200
    assert response.json()["email"] == EMAIL


def test_me_requires_valid_token(client: TestClient) -> None:
    client.cookies.clear()
    assert client.get("/api/v1/auth/me").status_code == 401

    header = {"Cookie": "access_token=not-a-token"}
    assert client.get("/api/v1/auth/me", headers=header).status_code == 401


def test_logout_revokes_access_and_refresh(client: TestClient) -> None:
    access = client.cookies["access_token"]
    token = client.cookies["refresh_token"]

    response = client.post("/api/v1/auth/logout")

    assert response.status_code == 204
    assert "access_token" not in client.cookies
    assert "refresh_token" not in client.cookies
    header = {"Cookie": f"access_token={access}"}
    assert client.get("/api/v1/auth/me", headers=header).status_code == 401
    assert refresh_with(client, token).status_code == 401


def test_logout_keeps_other_logins(client: TestClient) -> None:
    other = client.cookies["refresh_token"]
    client.cookies.clear()
    login(client)

    client.post("/api/v1/auth/logout")

    assert refresh_with(client, other).status_code == 204


def test_refresh_rotates_token_without_extending_expiry(
    client: TestClient, session: Session
) -> None:
    old = client.cookies["refresh_token"]

    response = refresh_with(client, old)

    assert response.status_code == 204
    assert response.cookies["refresh_token"] != old
    first, second = session.exec(select(RefreshToken)).all()
    assert first.session_id == second.session_id
    assert first.expires_at == second.expires_at
    assert client.get("/api/v1/auth/me").status_code == 200


def test_refresh_within_grace_issues_access_only(client: TestClient) -> None:
    old = client.cookies["refresh_token"]
    refresh_with(client, old)

    response = refresh_with(client, old)

    assert response.status_code == 204
    assert "access_token" in response.cookies
    assert "refresh_token" not in response.cookies


def test_refresh_reuse_revokes_login(client: TestClient, session: Session) -> None:
    old = client.cookies["refresh_token"]
    new = refresh_with(client, old).cookies["refresh_token"]
    age_rotation(session)

    assert refresh_with(client, old).status_code == 401
    assert refresh_with(client, new).status_code == 401


def test_refresh_rejects_expired_token(client: TestClient, session: Session) -> None:
    token = client.cookies["refresh_token"]
    row = session.exec(select(RefreshToken)).one()
    row.expires_at = utc_now() - timedelta(seconds=1)
    session.commit()

    assert refresh_with(client, token).status_code == 401


def test_login_limits_attempts_per_email(client: TestClient, session: Session) -> None:
    for _ in range(5):
        assert login(client, password="wrong-password").status_code == 401

    # 맞는 비밀번호도 거부하고, 거부한 요청은 기록하지 않는다
    assert login(client).status_code == 429
    assert len(session.exec(select(LoginAttempt)).all()) == 5

    for attempt in session.exec(select(LoginAttempt)).all():
        attempt.attempted_at = utc_now() - timedelta(minutes=16)
    session.commit()

    assert login(client).status_code == 204


def test_login_limits_attempts_per_ip(client: TestClient) -> None:
    for number in range(20):
        assert login(client, email=f"a{number}@example.com").status_code == 401

    assert login(client).status_code == 429


def test_login_success_clears_attempts(client: TestClient, session: Session) -> None:
    for _ in range(4):
        login(client, password="wrong-password")

    assert login(client).status_code == 204
    assert session.exec(select(LoginAttempt)).all() == []


def test_concurrent_attempts_respect_limit(test_engine: Engine) -> None:
    """실제로 커밋하는 별도 연결로 동시에 시도한다."""
    body = LoginRequest(email="race@example.com", password="wrong-password")

    def attempt(_: int) -> str:
        with Session(test_engine) as session:
            try:
                service.authenticate(session, body, "192.0.2.1")
            except TooManyLoginAttemptsError:
                return "limited"
            return "checked"

    try:
        with ThreadPoolExecutor(max_workers=10) as pool:
            results = list(pool.map(attempt, range(10)))
    finally:
        with Session(test_engine) as session:
            session.exec(delete(LoginAttempt))
            session.commit()

    assert results.count("checked") == 5
    assert results.count("limited") == 5


@pytest.mark.parametrize("origin", [None, "https://evil.example.com"])
def test_rejects_untrusted_origin(client: TestClient, origin: str | None) -> None:
    del client.headers["Origin"]
    headers = {"Origin": origin} if origin else {}

    response = client.post("/api/v1/auth/logout", headers=headers)

    assert response.status_code == 403
    assert client.get("/api/v1/auth/me").status_code == 200


def test_allows_own_origin(client: TestClient) -> None:
    headers = {"Origin": "https://testserver"}

    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 204


@pytest.mark.parametrize(
    ("trust", "expected"), [(True, "203.0.113.7"), (False, "127.0.0.1")]
)
def test_client_ip(
    client: TestClient,
    session: Session,
    monkeypatch: pytest.MonkeyPatch,
    trust: bool,
    expected: str,
) -> None:
    monkeypatch.setattr(settings, "trust_forwarded_for", trust)
    body = {"email": EMAIL, "password": "wrong-password"}
    headers = {"X-Forwarded-For": "198.51.100.1, 203.0.113.7"}

    client.post("/api/v1/auth/login", json=body, headers=headers)

    assert str(session.exec(select(LoginAttempt)).one().ip) == expected
