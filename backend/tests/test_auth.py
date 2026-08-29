"""Auth and watchlist endpoint tests."""

import pytest
from httpx import AsyncClient

from app.config import get_settings


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> None:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


async def test_register_and_login(client: AsyncClient) -> None:
    register = await client.post(
        "/api/auth/register",
        json={"email": "user@example.com", "password": "password123"},
    )
    assert register.status_code == 201
    token = register.json()["access_token"]
    assert token

    me = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "user@example.com"

    login = await client.post(
        "/api/auth/login",
        json={"email": "user@example.com", "password": "password123"},
    )
    assert login.status_code == 200


async def test_watchlist_crud(client: AsyncClient) -> None:
    register = await client.post(
        "/api/auth/register",
        json={"email": "watch@example.com", "password": "password123"},
    )
    headers = {"Authorization": f"Bearer {register.json()['access_token']}"}

    create = await client.post(
        "/api/watchlist",
        headers=headers,
        json={"ticker": "aapl", "alert_threshold_pct": 4.0},
    )
    assert create.status_code == 201
    item = create.json()
    assert item["ticker"] == "AAPL"

    listing = await client.get("/api/watchlist", headers=headers)
    assert listing.status_code == 200
    assert len(listing.json()) == 1

    updated = await client.patch(
        f"/api/watchlist/{item['id']}",
        headers=headers,
        json={"alert_threshold_pct": 5.0},
    )
    assert updated.status_code == 200
    assert updated.json()["alert_threshold_pct"] == 5.0

    deleted = await client.delete(f"/api/watchlist/{item['id']}", headers=headers)
    assert deleted.status_code == 204


async def test_settings_requires_auth(client: AsyncClient) -> None:
    response = await client.get("/api/settings")
    assert response.status_code == 401


async def test_settings_update(client: AsyncClient) -> None:
    register = await client.post(
        "/api/auth/register",
        json={"email": "settings@example.com", "password": "password123"},
    )
    headers = {"Authorization": f"Bearer {register.json()['access_token']}"}

    get_response = await client.get("/api/settings", headers=headers)
    assert get_response.status_code == 200
    assert get_response.json()["digest_time"] == "06:30"

    patch_response = await client.patch(
        "/api/settings",
        headers=headers,
        json={"telegram_chat_id": "12345", "digest_time": "07:00"},
    )
    assert patch_response.status_code == 200
    body = patch_response.json()
    assert body["telegram_chat_id"] == "12345"
    assert body["digest_time"] == "07:00"
