"""Collected post endpoints."""

from datetime import datetime

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import PostServiceDep
from app.api.tags import ApiTag
from app.enums import Sentiment
from app.schemas.errors import ErrorCode, ErrorResponse
from app.schemas.post import PostListResponse, PostRead
from app.services.common import SortOrder

router = APIRouter(prefix="/posts", tags=[ApiTag.POSTS])

_NOT_FOUND = {
    status.HTTP_404_NOT_FOUND: {"model": ErrorResponse},
}


@router.get("", response_model=PostListResponse, summary="List collected posts")
async def list_posts(
    service: PostServiceDep,
    ticker: str | None = Query(default=None, description="Filter by ticker symbol"),
    sentiment: Sentiment | None = Query(default=None, description="Filter by analysis sentiment"),
    source: str | None = Query(default=None, description="Filter by source username"),
    date_from: datetime | None = Query(default=None, description="Published on or after"),
    date_to: datetime | None = Query(default=None, description="Published on or before"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    sort_order: SortOrder = Query(default=SortOrder.DESC),
) -> PostListResponse:
    return await service.list_posts(
        ticker=ticker,
        sentiment=sentiment,
        source=source,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
        sort_order=sort_order,
    )


@router.get(
    "/{post_id}",
    response_model=PostRead,
    summary="Get a post with analysis details",
    responses=_NOT_FOUND,
)
async def get_post(post_id: int, service: PostServiceDep) -> PostRead:
    post = await service.get_by_id(post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"detail": "Post not found.", "code": ErrorCode.POST_NOT_FOUND.value},
        )
    return PostRead.model_validate(post)
