"""Deterministic aggregation of recent stock analyses into dashboard signals."""

from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.enums import EvidenceQuality, Sentiment
from app.models import Post, StockAnalysis
from app.schemas.signal import AggregatedSignal, StockAnalysisItem, StockDetail
from app.services.common import normalize_ticker

SENTIMENT_DIRECTION: dict[Sentiment, int] = {
    Sentiment.BULLISH: 1,
    Sentiment.BEARISH: -1,
    Sentiment.NEUTRAL: 0,
    Sentiment.UNCLEAR: 0,
}

EVIDENCE_WEIGHT: dict[EvidenceQuality, float] = {
    EvidenceQuality.HIGH: 1.0,
    EvidenceQuality.MEDIUM: 0.75,
    EvidenceQuality.LOW: 0.5,
    EvidenceQuality.UNKNOWN: 0.25,
}


@dataclass(frozen=True)
class MentionCounts:
    mentions: int
    bullish_mentions: int
    neutral_mentions: int
    bearish_mentions: int


def weighted_contribution(analysis: StockAnalysis) -> float:
    """One analysis contribution: direction × (confidence / 100) × evidence weight."""
    direction = SENTIMENT_DIRECTION[analysis.sentiment]
    confidence_factor = analysis.confidence / 100.0
    evidence_weight = EVIDENCE_WEIGHT[analysis.evidence_quality]
    return direction * confidence_factor * evidence_weight


def count_mentions(analyses: list[StockAnalysis]) -> MentionCounts:
    bullish = sum(1 for item in analyses if item.sentiment is Sentiment.BULLISH)
    bearish = sum(1 for item in analyses if item.sentiment is Sentiment.BEARISH)
    neutral = sum(
        1 for item in analyses if item.sentiment in (Sentiment.NEUTRAL, Sentiment.UNCLEAR)
    )
    return MentionCounts(
        mentions=len(analyses),
        bullish_mentions=bullish,
        neutral_mentions=neutral,
        bearish_mentions=bearish,
    )


def pick_company_name(analyses: list[StockAnalysis]) -> str:
    """Prefer the most common name, breaking ties with the newest analysis."""
    if not analyses:
        return ""

    counts = Counter(item.company_name for item in analyses if item.company_name)
    if not counts:
        return analyses[-1].company_name

    max_count = max(counts.values())
    candidates = {name for name, count in counts.items() if count == max_count}
    for item in reversed(analyses):
        if item.company_name in candidates:
            return item.company_name
    return next(iter(candidates))


def aggregate_analyses(analyses: list[StockAnalysis], *, ticker: str) -> AggregatedSignal:
    """Turn a ticker's recent analyses into one transparent dashboard signal."""
    if not analyses:
        raise ValueError("aggregate_analyses requires at least one analysis")

    counts = count_mentions(analyses)
    average_weighted = sum(weighted_contribution(item) for item in analyses) / counts.mentions
    signal_strength = round(abs(average_weighted) * 100)
    signal_strength = max(0, min(100, signal_strength))

    if average_weighted > 0:
        sentiment = Sentiment.BULLISH
    elif average_weighted < 0:
        sentiment = Sentiment.BEARISH
    else:
        sentiment = Sentiment.NEUTRAL

    return AggregatedSignal(
        ticker=normalize_ticker(ticker),
        company_name=pick_company_name(analyses),
        sentiment=sentiment,
        signal_strength=signal_strength,
        mentions=counts.mentions,
        bullish_mentions=counts.bullish_mentions,
        neutral_mentions=counts.neutral_mentions,
        bearish_mentions=counts.bearish_mentions,
    )


class SignalService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_signals(self, *, hours: int = 24, limit: int = 50) -> list[AggregatedSignal]:
        analyses = await self._fetch_recent_analyses(hours=hours)
        grouped = self._group_by_ticker(analyses)

        signals = [aggregate_analyses(items, ticker=ticker) for ticker, items in grouped.items()]
        signals.sort(key=lambda item: (-item.signal_strength, -item.mentions, item.ticker))
        return signals[:limit]

    async def get_stock_detail(self, ticker: str, *, hours: int = 24) -> StockDetail | None:
        normalized = normalize_ticker(ticker)
        analyses = await self._fetch_recent_analyses(hours=hours, ticker=normalized)
        if not analyses:
            return None

        aggregated = aggregate_analyses(analyses, ticker=normalized)
        items = [self._to_analysis_item(item) for item in self._sort_analyses(analyses)]
        return StockDetail(**aggregated.model_dump(), analyses=items)

    async def _fetch_recent_analyses(
        self,
        *,
        hours: int,
        ticker: str | None = None,
    ) -> list[StockAnalysis]:
        cutoff = datetime.now(tz=UTC) - timedelta(hours=hours)
        statement = (
            select(StockAnalysis)
            .join(Post, StockAnalysis.post_id == Post.id)
            .options(joinedload(StockAnalysis.post).joinedload(Post.source))
            .where(Post.published_at >= cutoff)
            .where(StockAnalysis.relevant.is_(True))
        )
        if ticker is not None:
            statement = statement.where(StockAnalysis.ticker == ticker)

        return list(await self._session.scalars(statement))

    @staticmethod
    def _group_by_ticker(analyses: list[StockAnalysis]) -> dict[str, list[StockAnalysis]]:
        grouped: dict[str, list[StockAnalysis]] = {}
        for item in analyses:
            grouped.setdefault(item.ticker, []).append(item)
        return grouped

    @staticmethod
    def _sort_analyses(analyses: list[StockAnalysis]) -> list[StockAnalysis]:
        return sorted(
            analyses,
            key=lambda item: (item.post.published_at, item.id),
            reverse=True,
        )

    @staticmethod
    def _to_analysis_item(analysis: StockAnalysis) -> StockAnalysisItem:
        return StockAnalysisItem(
            id=analysis.id,
            source=analysis.post.source.username,
            post_text=analysis.post.text,
            post_url=analysis.post.post_url,
            published_at=analysis.post.published_at,
            claim=analysis.claim,
            sentiment=analysis.sentiment,
            confidence=analysis.confidence,
            information_type=analysis.information_type,
            evidence_quality=analysis.evidence_quality,
            time_horizon=analysis.time_horizon,
            potential_impact=analysis.potential_impact,
            reasoning=analysis.reasoning,
            caveat=analysis.caveat,
        )
