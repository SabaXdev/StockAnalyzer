"""Post queries with filters for the dashboard posts page."""

from datetime import datetime

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.enums import Sentiment
from app.models import Post, Source, StockAnalysis
from app.schemas.post import PostListItem, PostListResponse
from app.services.common import SortOrder, apply_sort, normalize_ticker, normalize_username


class PostService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, post_id: int) -> Post | None:
        statement = (
            select(Post)
            .options(
                joinedload(Post.source),
                selectinload(Post.analyses),
            )
            .where(Post.id == post_id)
        )
        return await self._session.scalar(statement)

    async def list_posts(
        self,
        *,
        ticker: str | None = None,
        sentiment: Sentiment | None = None,
        source: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        limit: int = 50,
        offset: int = 0,
        sort_order: SortOrder = SortOrder.DESC,
    ) -> PostListResponse:
        filters: list[object] = []
        if source is not None:
            filters.append(Source.username == normalize_username(source))
        if date_from is not None:
            filters.append(Post.published_at >= date_from)
        if date_to is not None:
            filters.append(Post.published_at <= date_to)

        analysis_filters: list[object] = []
        if ticker is not None:
            analysis_filters.append(func.upper(StockAnalysis.ticker) == normalize_ticker(ticker))
        if sentiment is not None:
            analysis_filters.append(StockAnalysis.sentiment == sentiment)

        count_statement = (
            select(func.count(func.distinct(Post.id)))
            .join(Source, Post.source_id == Source.id)
            .outerjoin(StockAnalysis, StockAnalysis.post_id == Post.id)
            .where(*filters)
        )
        if analysis_filters:
            count_statement = count_statement.where(*analysis_filters)

        total = int(await self._session.scalar(count_statement) or 0)

        statement: Select[tuple[Post]] = (
            select(Post)
            .join(Source, Post.source_id == Source.id)
            .options(joinedload(Post.source), selectinload(Post.analyses))
            .where(*filters)
        )
        if analysis_filters:
            statement = statement.join(StockAnalysis, StockAnalysis.post_id == Post.id).where(
                *analysis_filters
            )
        statement = apply_sort(statement.distinct(), Post.published_at, sort_order).limit(limit).offset(
            offset
        )

        posts = list(await self._session.scalars(statement))
        items = [self._to_list_item(post, ticker=ticker, sentiment=sentiment) for post in posts]
        return PostListResponse(items=items, total=total)

    def _to_list_item(
        self,
        post: Post,
        *,
        ticker: str | None,
        sentiment: Sentiment | None,
    ) -> PostListItem:
        analysis = self._select_analysis(post.analyses, ticker=ticker, sentiment=sentiment)
        return PostListItem(
            id=post.id,
            source=post.source.username,
            x_post_id=post.x_post_id,
            text=post.text,
            post_url=post.post_url,
            ticker=analysis.ticker if analysis else None,
            sentiment=analysis.sentiment if analysis else None,
            confidence=analysis.confidence if analysis else None,
            published_at=post.published_at,
        )

    def _select_analysis(
        self,
        analyses: list[StockAnalysis],
        *,
        ticker: str | None,
        sentiment: Sentiment | None,
    ) -> StockAnalysis | None:
        if not analyses:
            return None

        candidates = analyses
        if ticker is not None:
            normalized = normalize_ticker(ticker)
            candidates = [item for item in candidates if item.ticker.upper() == normalized]
        if sentiment is not None:
            candidates = [item for item in candidates if item.sentiment == sentiment]

        if not candidates:
            return None

        return max(candidates, key=lambda item: (item.confidence, item.id))
