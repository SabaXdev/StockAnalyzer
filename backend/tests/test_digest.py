"""Daily digest pipeline tests (Phase 1, mocked AI)."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

from httpx import AsyncClient

from app.enums import DigestRunStatus
from app.models import DigestRun, StockSynthesis


async def _register(client: AsyncClient, email: str) -> dict[str, str]:
    response = await client.post(
        "/api/auth/register",
        json={"email": email, "password": "password123"},
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def test_digest_requires_auth(client: AsyncClient) -> None:
    response = await client.get("/api/digest/latest")
    assert response.status_code == 401


async def test_digest_run_with_watchlist(client: AsyncClient, session) -> None:
    headers = await _register(client, "digest@example.com")
    await client.post("/api/watchlist", headers=headers, json={"ticker": "MSFT"})

    fake_synthesis = StockSynthesis(
        ticker="MSFT",
        digest_date=datetime.now(tz=UTC).date(),
        summary="Test summary",
        short_view="Short",
        long_view="Long",
        thesis="Thesis",
        thesis_delta="Delta",
    )

    with (
        patch("app.services.digest_service.XCollector.collect", new_callable=AsyncMock) as mock_collect,
        patch(
            "app.services.digest_service.SynthesisService.synthesize_tickers",
            new_callable=AsyncMock,
            return_value=[fake_synthesis],
        ),
        patch("app.services.digest_service.IngestionService.ingest", new_callable=AsyncMock, return_value=[]),
    ):
        from app.collectors.base import CollectorResult

        mock_collect.return_value = CollectorResult()
        response = await client.post("/api/digest/run", headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == DigestRunStatus.COMPLETED.value
    assert body["syntheses_created"] == 1


async def test_get_latest_digest(client: AsyncClient, session) -> None:
    headers = await _register(client, "latest@example.com")
    session.add(
        DigestRun(
            started_at=datetime.now(tz=UTC),
            completed_at=datetime.now(tz=UTC),
            status=DigestRunStatus.COMPLETED,
            items_collected=3,
            syntheses_created=2,
        )
    )
    await session.commit()

    response = await client.get("/api/digest/latest", headers=headers)
    assert response.status_code == 200
    assert response.json()["items_collected"] == 3
