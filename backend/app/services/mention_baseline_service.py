"""Rolling daily mention counts used for history charts and spike context."""

from datetime import UTC, date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.logging_config import get_logger
from app.models import Item, MentionBaseline
from app.services.common import normalize_ticker

logger = get_logger(__name__)

ROLLING_WINDOW_DAYS = 30


class MentionBaselineService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def update_baselines(self, tickers: list[str], *, as_of: date | None = None) -> int:
        """Record today's mention count and rolling average for each ticker."""
        if not tickers:
            return 0

        today = as_of or datetime.now(tz=UTC).date()
        updated = 0

        for ticker in tickers:
            normalized = normalize_ticker(ticker)
            mention_count = await self._count_mentions_for_date(normalized, today)
            avg_daily = await self._rolling_average(normalized, today, mention_count)

            existing = await self._session.scalar(
                select(MentionBaseline).where(
                    MentionBaseline.ticker == normalized,
                    MentionBaseline.baseline_date == today,
                )
            )
            if existing is None:
                self._session.add(
                    MentionBaseline(
                        ticker=normalized,
                        baseline_date=today,
                        mention_count=mention_count,
                        avg_daily_mentions=avg_daily,
                    )
                )
            else:
                existing.mention_count = mention_count
                existing.avg_daily_mentions = avg_daily
            updated += 1

        await self._session.commit()
        logger.info("Updated mention baselines for %s tickers on %s", updated, today)
        return updated

    async def _count_mentions_for_date(self, ticker: str, day: date) -> int:
        count = await self._session.scalar(
            select(func.count(Item.id)).where(
                Item.ticker == ticker,
                func.date(Item.published_at) == day,
            )
        )
        return int(count or 0)

    async def _rolling_average(self, ticker: str, today: date, today_count: int) -> float:
        window_start = today - timedelta(days=ROLLING_WINDOW_DAYS - 1)
        rows = await self._session.scalars(
            select(MentionBaseline).where(
                MentionBaseline.ticker == ticker,
                MentionBaseline.baseline_date >= window_start,
                MentionBaseline.baseline_date < today,
            )
        )
        prior_counts = [row.mention_count for row in rows]
        counts = prior_counts + [today_count]
        return round(sum(counts) / len(counts), 2)
