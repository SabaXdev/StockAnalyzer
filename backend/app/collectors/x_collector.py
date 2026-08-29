"""X collector wrapping existing collection + analysis pipeline."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.collectors.base import CollectorItem, CollectorResult
from app.config import Settings, get_settings
from app.enums import SourceType
from app.logging_config import get_logger
from app.models import Post, StockAnalysis
from app.services.collection_service import CollectionService
from app.services.common import normalize_ticker

logger = get_logger(__name__)


class XCollector:
    def __init__(self, session: AsyncSession, *, settings: Settings | None = None) -> None:
        self._session = session
        self._settings = settings or get_settings()

    async def collect(self, tickers: list[str]) -> CollectorResult:
        watchlist = {normalize_ticker(t) for t in tickers}
        result = CollectorResult()

        try:
            summary = await CollectionService(self._session, settings=self._settings).run()
            if summary.errors:
                result.errors.extend(summary.errors)
        except Exception as exc:
            result.errors.append(f"X collection failed: {exc}")
            return result

        cutoff_posts = list(
            await self._session.scalars(
                select(Post)
                .options(joinedload(Post.source))
                .order_by(Post.collected_at.desc())
                .limit(200)
            )
        )
        posts_by_id = {post.id: post for post in cutoff_posts}
        if not posts_by_id:
            return result

        analyses = await self._session.scalars(
            select(StockAnalysis).where(
                StockAnalysis.post_id.in_(posts_by_id),
                StockAnalysis.relevant.is_(True),
            )
        )

        seen: set[tuple[str, int]] = set()
        for analysis in analyses:
            if analysis.ticker not in watchlist:
                continue
            key = (analysis.ticker, analysis.post_id)
            if key in seen:
                continue
            seen.add(key)

            post = posts_by_id.get(analysis.post_id)
            if post is None:
                continue

            result.items.append(
                CollectorItem(
                    source_type=SourceType.X,
                    external_id=f"x-{post.x_post_id}-{analysis.ticker}",
                    ticker=analysis.ticker,
                    title=f"@{post.source.username if post.source else 'unknown'}: {analysis.claim[:120]}",
                    body=post.text,
                    url=post.post_url,
                    published_at=post.published_at,
                    post_id=post.id,
                    raw_payload={
                        "sentiment": analysis.sentiment.value,
                        "confidence": analysis.confidence,
                        "claim": analysis.claim,
                    },
                )
            )

        logger.info("X collector produced %s items for watchlist", len(result.items))
        return result
