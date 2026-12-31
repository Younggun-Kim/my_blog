import pytest
from fastapi.testclient import TestClient
from httpx import Response

EMAIL = "user@example.com"
PASSWORD = "test-password"


@pytest.fixture(autouse=True)
def app_client(client: TestClient) -> None:
    """앱은 Origin을 보내지 않는다."""
    del client.headers["Origin"]


@pytest.fixture
def tokens(client: TestClient) -> dict:
    body = {"email": EMAIL, "password": PASSWORD, "name": "홍길동"}
    response = client.post("/api/v1/auth/app/signup", json=body)
    assert response.status_code == 201
    return response.json()


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def refresh(client: TestClient, token: str) -> Response:
    return client.post("/api/v1/auth/app/refresh", json={"refresh_token": token})


def me(client: TestClient, token: str) -> Response:
    return client.get("/api/v1/auth/me", headers=bearer(token))


def test_app_signup_and_login_return_tokens_without_cookies(
    client: TestClient, tokens: dict
) -> None:
    body = {"email": EMAIL, "password": PASSWORD}
    response = client.post("/api/v1/auth/app/login", json=body)

    assert response.status_code == 200
    assert "set-cookie" not in response.headers
    assert response.json()["token_type"] == "bearer"
    assert response.json()["expires_in"] == 900
    assert me(client, response.json()["access_token"]).json()["email"] == EMAIL
    assert me(client, tokens["access_token"]).status_code == 200


def test_app_login_shares_rejection_and_limit(client: TestClient, tokens: dict) -> None:
    body = {"email": EMAIL, "password": "wrong-password"}
    for _ in range(5):
        assert client.post("/api/v1/auth/app/login", json=body).status_code == 401

    assert client.post("/api/v1/auth/app/login", json=body).status_code == 429


def test_app_refresh_rotates_token(client: TestClient, tokens: dict) -> None:
    old = tokens["refresh_token"]

    first = refresh(client, old)
    again = refresh(client, old)

    assert first.status_code == 200
    assert "set-cookie" not in first.headers
    assert first.json()["refresh_token"] != old
    assert first.json()["refresh_expires_at"] == tokens["refresh_expires_at"]
    # 유예 시간 안의 재요청은 액세스 토큰만 준다
    assert again.status_code == 200
    assert again.json()["refresh_token"] is None


def test_app_logout_revokes_login(client: TestClient, tokens: dict) -> None:
    response = client.post(
        "/api/v1/auth/app/logout",
        json={"refresh_token": tokens["refresh_token"]},
        headers=bearer(tokens["access_token"]),
    )

    assert response.status_code == 204
    assert me(client, tokens["access_token"]).status_code == 401
    assert refresh(client, tokens["refresh_token"]).status_code == 401


def test_app_endpoints_ignore_cookies(client: TestClient, tokens: dict) -> None:
    client.cookies.set("refresh_token", tokens["refresh_token"])

    assert client.post("/api/v1/auth/app/refresh", json={}).status_code == 422


def test_bearer_header_wins_over_cookie(client: TestClient, tokens: dict) -> None:
    client.cookies.set("access_token", tokens["access_token"])

    assert me(client, "not-a-token").status_code == 401


def test_bearer_request_needs_no_origin(client: TestClient) -> None:
    response = client.post("/api/v1/auth/logout", headers=bearer("any"))

    assert response.status_code == 204


def test_bearer_request_with_cookie_needs_origin(
    client: TestClient, tokens: dict
) -> None:
    client.cookies.set("access_token", tokens["access_token"])

    response = client.post("/api/v1/auth/logout", headers=bearer("any"))

    assert response.status_code == 403
