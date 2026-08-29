"""90-day history queries and retention cleanup."""

from datetime import UTC, date, datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.enums import ItemSentiment
from app.logging_config import get_logger
from app.models import (
    AnomalyEvent,
    DigestRun,
    Item,
    ItemScore,
    MentionBaseline,
    PriceSnapshot,
    StockSynthesis,
)
from app.schemas.history import HistoryPoint, SentimentHistoryResponse, ThesisHistoryItem
from app.services.common import normalize_ticker

logger = get_logger(__name__)

SENTIMENT_SCORE = {
    ItemSentiment.POSITIVE: 1.0,
    ItemSentiment.NEGATIVE: -1.0,
    ItemSentiment.NEUTRAL: 0.0,
    ItemSentiment.MIXED: 0.0,
}


class HistoryService:
    def __init__(self, session: AsyncSession, *, settings: Settings | None = None) -> None:
        self._session = session
        self._settings = settings or get_settings()

    async def get_sentiment_history(self, ticker: str, *, days: int = 90) -> SentimentHistoryResponse:
        normalized = normalize_ticker(ticker)
        days = min(days, self._settings.history_retention_days)
        cutoff = datetime.now(tz=UTC) - timedelta(days=days)
        rows = await self._session.execute(
            select(
                func.date(Item.published_at).label("day"),
                func.avg(ItemScore.importance).label("avg_importance"),
                func.count(Item.id).label("mention_count"),
            )
            .join(ItemScore, ItemScore.item_id == Item.id)
            .where(Item.ticker == normalized, Item.published_at >= cutoff)
            .group_by(func.date(Item.published_at))
            .order_by(func.date(Item.published_at))
        )

        score_rows = await self._session.execute(
            select(
                func.date(Item.published_at).label("day"),
                ItemScore.sentiment,
            )
            .join(ItemScore, ItemScore.item_id == Item.id)
            .where(Item.ticker == normalized, Item.published_at >= cutoff)
        )
        sentiment_by_day: dict[date, list[float]] = {}
        for day, sentiment in score_rows.all():
            sentiment_by_day.setdefault(day, []).append(SENTIMENT_SCORE[sentiment])

        baseline_rows = await self._session.scalars(
            select(MentionBaseline).where(
                MentionBaseline.ticker == normalized,
                MentionBaseline.baseline_date >= cutoff.date(),
            )
        )
        baseline_by_day = {row.baseline_date: row.avg_daily_mentions for row in baseline_rows}

        points: list[HistoryPoint] = []
        for day, avg_importance, mention_count in rows.all():
            day_scores = sentiment_by_day.get(day, [])
            avg_sentiment = sum(day_scores) / len(day_scores) if day_scores else 0.0
            baseline = baseline_by_day.get(day)
            points.append(
                HistoryPoint(
                    date=str(day),
                    sentiment_score=round(avg_sentiment, 3),
                    mention_count=int(mention_count),
                    avg_importance=round(float(avg_importance or 0), 2),
                    avg_daily_mentions=baseline,
                )
            )

        return SentimentHistoryResponse(ticker=normalized, days=days, points=points)

    async def get_thesis_history(self, ticker: str, *, days: int = 90) -> list[ThesisHistoryItem]:
        days = min(days, self._settings.history_retention_days)
        cutoff = datetime.now(tz=UTC).date() - timedelta(days=days)
        rows = await self._session.scalars(
            select(StockSynthesis)
            .where(StockSynthesis.ticker == ticker.upper(), StockSynthesis.digest_date >= cutoff)
            .order_by(StockSynthesis.digest_date.desc())
        )
        return [
            ThesisHistoryItem(
                digest_date=str(row.digest_date),
                summary=row.summary,
                thesis=row.thesis,
                thesis_delta=row.thesis_delta,
            )
            for row in rows
        ]

    async def purge_old_data(self) -> dict[str, int]:
        cutoff_dt = datetime.now(tz=UTC) - timedelta(days=self._settings.history_retention_days)
        cutoff_date = cutoff_dt.date()
        counts: dict[str, int] = {}

        # Items cascade-delete their scores; delete scores first only when orphaned.
        item_result = await self._session.execute(
            delete(Item).where(Item.published_at < cutoff_dt)
        )
        counts[Item.__tablename__] = item_result.rowcount or 0

        orphan_scores = await self._session.execute(
            delete(ItemScore).where(
                ~ItemScore.item_id.in_(select(Item.id))
            )
        )
        counts[f"{ItemScore.__tablename__}_orphans"] = orphan_scores.rowcount or 0

        for model, column in (
            (PriceSnapshot, PriceSnapshot.snapshot_at),
            (AnomalyEvent, AnomalyEvent.detected_at),
            (MentionBaseline, MentionBaseline.baseline_date),
            (DigestRun, DigestRun.started_at),
        ):
            if column.key == "baseline_date":
                result = await self._session.execute(delete(model).where(column < cutoff_date))
            else:
                result = await self._session.execute(delete(model).where(column < cutoff_dt))
            counts[model.__tablename__] = result.rowcount or 0

        synth_result = await self._session.execute(
            delete(StockSynthesis).where(StockSynthesis.digest_date < cutoff_date)
        )
        counts[StockSynthesis.__tablename__] = synth_result.rowcount or 0

        await self._session.commit()
        logger.info("Retention cleanup removed: %s", counts)
        return counts
