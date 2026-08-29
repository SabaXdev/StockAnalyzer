"""Analyst recommendations and earnings calendar via Finnhub."""

from datetime import UTC, datetime, timedelta

import httpx

from app.collectors.base import CollectorItem, CollectorResult
from app.config import Settings, get_settings
from app.enums import SourceType
from app.logging_config import get_logger
from app.services.common import normalize_ticker

logger = get_logger(__name__)


class RatingsCollector:
    def __init__(self, *, settings: Settings | None = None, client: httpx.AsyncClient | None = None) -> None:
        self._settings = settings or get_settings()
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(timeout=30.0)

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def collect(self, tickers: list[str]) -> CollectorResult:
        result = CollectorResult()
        api_key = self._settings.finnhub_api_key
        if not api_key:
            result.errors.append("FINNHUB_API_KEY not configured; skipping ratings collector")
            return result

        today = datetime.now(tz=UTC).date()
        end = today + timedelta(days=7)

        try:
            for ticker in tickers:
                normalized = normalize_ticker(ticker)

                rec_response = await self._client.get(
                    "https://finnhub.io/api/v1/stock/recommendation",
                    params={"symbol": normalized, "token": api_key},
                )
                if rec_response.is_success:
                    recs = rec_response.json()
                    if isinstance(recs, list) and recs:
                        latest = recs[0]
                        body = (
                            f"Analyst consensus period {latest.get('period')}: "
                            f"strongBuy={latest.get('strongBuy')}, buy={latest.get('buy')}, "
                            f"hold={latest.get('hold')}, sell={latest.get('sell')}"
                        )
                        result.items.append(
                            CollectorItem(
                                source_type=SourceType.RATINGS,
                                external_id=f"ratings-{normalized}-{latest.get('period')}",
                                ticker=normalized,
                                title=f"{normalized} analyst ratings",
                                body=body,
                                url=None,
                                published_at=datetime.now(tz=UTC),
                                raw_payload=latest,
                            )
                        )

                cal_response = await self._client.get(
                    "https://finnhub.io/api/v1/calendar/earnings",
                    params={
                        "symbol": normalized,
                        "from": today.isoformat(),
                        "to": end.isoformat(),
                        "token": api_key,
                    },
                )
                if cal_response.is_success:
                    entries = cal_response.json().get("earningsCalendar", [])
                    for entry in entries[:3]:
                        date_str = entry.get("date", today.isoformat())
                        result.items.append(
                            CollectorItem(
                                source_type=SourceType.RATINGS,
                                external_id=f"earnings-{normalized}-{date_str}",
                                ticker=normalized,
                                title=f"{normalized} earnings on {date_str}",
                                body=f"EPS estimate: {entry.get('epsEstimate')}, quarter: {entry.get('quarter')}",
                                url=None,
                                published_at=datetime.fromisoformat(date_str).replace(tzinfo=UTC),
                                raw_payload=entry,
                            )
                        )
        except httpx.HTTPError as exc:
            result.errors.append(f"Ratings collector error: {exc}")
        finally:
            await self.aclose()

        logger.info("Ratings collector produced %s items", len(result.items))
        return result
