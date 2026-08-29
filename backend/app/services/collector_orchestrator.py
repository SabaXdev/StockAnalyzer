"""Runs data collectors and merges results.

Collectors that use the shared AsyncSession run sequentially; others run in
parallel. AsyncSession is not safe for concurrent use across tasks.
"""

from __future__ import annotations

import asyncio
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from app.collectors.base import CollectorItem, CollectorResult
from app.collectors.market_collector import MarketCollector
from app.collectors.news_collector import NewsCollector
from app.collectors.ratings_collector import RatingsCollector
from app.collectors.sec_collector import SecCollector
from app.collectors.x_collector import XCollector
from app.config import Settings, get_settings
from app.enums import SourceType
from app.logging_config import get_logger

logger = get_logger(__name__)

SOURCE_ALIASES: dict[str, SourceType] = {
    "x": SourceType.X,
    "news": SourceType.NEWS,
    "sec": SourceType.SEC,
    "market": SourceType.MARKET,
    "ratings": SourceType.RATINGS,
}


class Collector(Protocol):
    async def collect(self, tickers: list[str]) -> CollectorResult: ...


class CollectorOrchestrator:
    """Fan-out to every registered collector, then merge and filter by enabled sources."""

    def __init__(self, session: AsyncSession, *, settings: Settings | None = None) -> None:
        self._session = session
        self._settings = settings or get_settings()

    async def collect(
        self,
        tickers: list[str],
        *,
        enabled_by_ticker: dict[str, set[SourceType]] | None = None,
    ) -> CollectorResult:
        if not tickers:
            return CollectorResult()

        session_collectors: list[Collector] = [
            XCollector(self._session, settings=self._settings),
            MarketCollector(session=self._session, settings=self._settings),
        ]
        parallel_collectors: list[Collector] = [
            NewsCollector(settings=self._settings),
            SecCollector(settings=self._settings),
            RatingsCollector(settings=self._settings),
        ]

        results: list[CollectorResult | BaseException] = []
        for collector in session_collectors:
            try:
                results.append(await collector.collect(tickers))
            except Exception as exc:
                results.append(exc)

        parallel_results = await asyncio.gather(
            *[collector.collect(tickers) for collector in parallel_collectors],
            return_exceptions=True,
        )
        results.extend(parallel_results)

        merged = CollectorResult()
        for result in results:
            if isinstance(result, Exception):
                merged.errors.append(str(result))
                continue
            merged.errors.extend(result.errors)
            merged.items.extend(result.items)

        if enabled_by_ticker:
            merged.items = self._filter_by_enabled_sources(merged.items, enabled_by_ticker)

        logger.info(
            "Collector orchestrator returned %s items (%s errors)",
            len(merged.items),
            len(merged.errors),
        )
        return merged

    @staticmethod
    def _filter_by_enabled_sources(
        items: list[CollectorItem],
        enabled_by_ticker: dict[str, set[SourceType]],
    ) -> list[CollectorItem]:
        filtered: list[CollectorItem] = []
        for item in items:
            enabled = enabled_by_ticker.get(item.ticker)
            if enabled is None or item.source_type in enabled:
                filtered.append(item)
        return filtered

    @staticmethod
    def parse_enabled_sources(raw: str) -> set[SourceType]:
        sources: set[SourceType] = set()
        for part in raw.split(","):
            key = part.strip().lower()
            if key in SOURCE_ALIASES:
                sources.add(SOURCE_ALIASES[key])
        return sources
