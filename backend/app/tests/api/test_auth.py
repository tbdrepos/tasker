import pytest
from httpx import AsyncClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_root(client: AsyncClient) -> None:
    response = await client.get("/")
    assert response.status_code == 200
    assert response.json()["message"] == "Tasker API"


@pytest.mark.asyncio
async def test_register_and_login(client: AsyncClient) -> None:
    register_response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@example.com",
            "username": "alice",
            "password": "securepass",
        },
    )
    assert register_response.status_code == 201

    login_response = await client.post(
        "/api/v1/auth/login",
        data={"username": "alice@example.com", "password": "securepass"},
    )
    assert login_response.status_code == 200
    body = login_response.json()
    assert "access_token" in body
    assert "refresh_token" in body


@pytest.mark.asyncio
async def test_refresh_rotates_token(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "bob@example.com",
            "username": "bob",
            "password": "securepass",
        },
    )
    login_response = await client.post(
        "/api/v1/auth/login",
        data={"username": "bob@example.com", "password": "securepass"},
    )
    refresh_token = login_response.json()["refresh_token"]

    refreshed = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refreshed.status_code == 200
    new_refresh = refreshed.json()["refresh_token"]
    assert new_refresh != refresh_token
    assert "access_token" in refreshed.json()

    # The previous refresh token was rotated and must not be reusable.
    reused = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert reused.status_code == 401


@pytest.mark.asyncio
async def test_logout_revokes_refresh_token(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "cara@example.com",
            "username": "cara",
            "password": "securepass",
        },
    )
    login_response = await client.post(
        "/api/v1/auth/login",
        data={"username": "cara@example.com", "password": "securepass"},
    )
    refresh_token = login_response.json()["refresh_token"]

    logout_response = await client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": refresh_token},
    )
    assert logout_response.status_code == 204

    refreshed = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refreshed.status_code == 401


@pytest.mark.asyncio
async def test_login_reports_database_outage(client: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def fail_execute(self, *args, **kwargs):
        raise OperationalError("SELECT 1", {}, OSError("connection refused"))

    monkeypatch.setattr(AsyncSession, "execute", fail_execute)
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": "alice@example.com", "password": "securepass"},
    )
    assert response.status_code == 503


@pytest.mark.asyncio
async def test_me_stays_unauthorized_only_for_bad_tokens(
    client: AsyncClient, auth_headers: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    async def fail_execute(self, *args, **kwargs):
        raise OperationalError("SELECT 1", {}, OSError("connection refused"))

    monkeypatch.setattr(AsyncSession, "execute", fail_execute)
    response = await client.get("/api/v1/auth/me", headers=auth_headers)
    # Token was valid. The outage must not look like a logged-out session.
    assert response.status_code == 503
