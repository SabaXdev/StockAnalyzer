"""Price and volume snapshots via Finnhub or Polygon."""

from datetime import UTC, datetime

import httpx

from app.collectors.base import CollectorItem, CollectorResult
from app.config import Settings, get_settings
from app.enums import SourceType
from app.logging_config import get_logger
from app.models import PriceSnapshot
from app.services.common import normalize_ticker
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)


class MarketCollector:
    def __init__(
        self,
        *,
        session: AsyncSession | None = None,
        settings: Settings | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._session = session
        self._settings = settings or get_settings()
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(timeout=30.0)

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def collect(self, tickers: list[str]) -> CollectorResult:
        result = CollectorResult()
        now = datetime.now(tz=UTC)

        if not self._settings.finnhub_api_key and not self._settings.polygon_api_key:
            result.errors.append("FINNHUB_API_KEY or POLYGON_API_KEY required for market collector")
            return result

        try:
            for ticker in tickers:
                normalized = normalize_ticker(ticker)
                quote = await self._fetch_quote(normalized)
                if quote is None:
                    continue

                if self._session is not None:
                    snapshot = PriceSnapshot(
                        ticker=normalized,
                        snapshot_at=now,
                        open=quote.get("o"),
                        high=quote.get("h"),
                        low=quote.get("l"),
                        close=quote["c"],
                        volume=int(quote.get("v", 0)),
                    )
                    self._session.add(snapshot)

                change_pct = quote.get("dp")
                body = (
                    f"Price: {quote.get('c')} (change {change_pct}%). "
                    f"Volume: {quote.get('v', 'N/A')}."
                )
                result.items.append(
                    CollectorItem(
                        source_type=SourceType.MARKET,
                        external_id=f"market-{normalized}-{now.date().isoformat()}",
                        ticker=normalized,
                        title=f"{normalized} market snapshot",
                        body=body,
                        url=None,
                        published_at=now,
                        raw_payload=quote,
                    )
                )

            if self._session is not None:
                await self._session.commit()
        except Exception as exc:
            result.errors.append(f"Market collector error: {exc}")
        finally:
            await self.aclose()

        logger.info("Market collector produced %s items", len(result.items))
        return result

    async def _fetch_quote(self, ticker: str) -> dict | None:
        if self._settings.finnhub_api_key:
            response = await self._client.get(
                "https://finnhub.io/api/v1/quote",
                params={"symbol": ticker, "token": self._settings.finnhub_api_key},
            )
            if response.is_success:
                data = response.json()
                if data.get("c"):
                    return {
                        "c": data["c"],
                        "o": data.get("o"),
                        "h": data.get("h"),
                        "l": data.get("l"),
                        "pc": data.get("pc"),
                        "d": data.get("d"),
                        "dp": data.get("dp"),
                        "v": 0,
                    }

        if self._settings.polygon_api_key:
            snapshot = await self._fetch_polygon_snapshot(ticker)
            if snapshot is not None:
                return snapshot

        return None

    async def _fetch_polygon_snapshot(self, ticker: str) -> dict | None:
        prev_response = await self._client.get(
            f"https://api.polygon.io/v2/aggs/ticker/{ticker}/prev",
            params={"apiKey": self._settings.polygon_api_key},
        )
        if not prev_response.is_success:
            return None
        results = prev_response.json().get("results", [])
        if not results:
            return None
        bar = results[0]

        change_pct = None
        last_response = await self._client.get(
            f"https://api.polygon.io/v2/last/trade/{ticker}",
            params={"apiKey": self._settings.polygon_api_key},
        )
        last_price = bar.get("c")
        if last_response.is_success:
            last = last_response.json().get("results", {})
            last_price = last.get("p", last_price)
            if bar.get("o") and bar["o"] != 0:
                change_pct = ((last_price - bar["o"]) / bar["o"]) * 100

        return {
            "c": last_price,
            "o": bar.get("o"),
            "h": bar.get("h"),
            "l": bar.get("l"),
            "pc": bar.get("c"),
            "v": bar.get("v"),
            "dp": change_pct,
        }

    async def fetch_current_quote(self, ticker: str) -> dict | None:
        return await self._fetch_quote(normalize_ticker(ticker))
