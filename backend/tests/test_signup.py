from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlmodel import Session, select

from app.domains.auth.service import password_hash
from app.models.users import User

PASSWORD = "test-password"


def signup(client: TestClient, **overrides: Any) -> Response:
    body = {"email": "user@example.com", "password": PASSWORD, "name": "홍길동"}
    return client.post("/api/v1/auth/signup", json=body | overrides)


def find_users(session: Session) -> list[User]:
    return list(session.exec(select(User)).all())


def test_signup(client: TestClient, session: Session) -> None:
    response = signup(client)

    assert response.status_code == 201
    [user] = find_users(session)
    assert response.json() == {
        "id": str(user.id),
        "email": "user@example.com",
        "name": "홍길동",
    }
    assert user.password_hash.startswith("$argon2id$")
    assert password_hash.verify(PASSWORD, user.password_hash)


def test_signup_stores_email_in_lowercase(client: TestClient, session: Session) -> None:
    response = signup(client, email="User@Example.COM")

    assert response.status_code == 201
    assert response.json()["email"] == "user@example.com"
    assert [user.email for user in find_users(session)] == ["user@example.com"]


@pytest.mark.parametrize("email", ["user@example.com", "USER@example.com"])
def test_signup_rejects_duplicate_email(
    client: TestClient, session: Session, email: str
) -> None:
    signup(client)

    response = signup(client, email=email)

    assert response.status_code == 409
    assert len(find_users(session)) == 1


def test_signup_rejects_email_saved_after_lookup(
    client: TestClient, session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    """동시 가입: 조회에는 없었지만 저장할 때 UNIQUE 제약에 걸리는 경우."""
    signup(client)

    class NoResult:
        def first(self) -> None:
            return None

    with monkeypatch.context() as patch:
        patch.setattr(session, "exec", lambda statement: NoResult())
        response = signup(client)

    assert response.status_code == 409
    assert len(find_users(session)) == 1


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("password", "a" * 8),
        ("password", "a" * 64),
        ("name", "가"),
        ("name", "가" * 30),
    ],
)
def test_signup_accepts_length_boundary(
    client: TestClient, field: str, value: str
) -> None:
    response = signup(client, **{field: value})

    assert response.status_code == 201


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("email", "not-an-email"),
        ("password", "a" * 7),
        ("password", "a" * 65),
        ("name", ""),
        ("name", "가" * 31),
    ],
)
def test_signup_rejects_invalid_input(
    client: TestClient, session: Session, field: str, value: str
) -> None:
    response = signup(client, **{field: value})

    assert response.status_code == 422
    assert find_users(session) == []
