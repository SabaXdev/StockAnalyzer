"""Finnhub company news collector."""

from datetime import UTC, datetime, timedelta

import httpx

from app.collectors.base import CollectorItem, CollectorResult
from app.config import Settings, get_settings
from app.enums import SourceType
from app.logging_config import get_logger
from app.services.common import normalize_ticker

logger = get_logger(__name__)


class NewsCollector:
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
            result.errors.append("FINNHUB_API_KEY not configured; skipping news collector")
            return result

        end = datetime.now(tz=UTC).date()
        start = end - timedelta(days=1)

        try:
            for ticker in tickers:
                normalized = normalize_ticker(ticker)
                url = "https://finnhub.io/api/v1/company-news"
                response = await self._client.get(
                    url,
                    params={
                        "symbol": normalized,
                        "from": start.isoformat(),
                        "to": end.isoformat(),
                        "token": api_key,
                    },
                )
                if not response.is_success:
                    result.errors.append(f"News fetch failed for {normalized}: HTTP {response.status_code}")
                    continue

                articles = response.json()
                if not isinstance(articles, list):
                    continue

                for article in articles[:10]:
                    article_id = str(article.get("id", article.get("url", "")))
                    published = datetime.fromtimestamp(
                        article.get("datetime", 0),
                        tz=UTC,
                    )
                    result.items.append(
                        CollectorItem(
                            source_type=SourceType.NEWS,
                            external_id=f"finnhub-{article_id}",
                            ticker=normalized,
                            title=article.get("headline"),
                            body=article.get("summary") or article.get("headline") or "",
                            url=article.get("url"),
                            published_at=published,
                            raw_payload=article,
                        )
                    )
        except httpx.HTTPError as exc:
            result.errors.append(f"News collector error: {exc}")
        finally:
            await self.aclose()

        logger.info("News collector produced %s items", len(result.items))
        return result
