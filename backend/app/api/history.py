"""90-day history endpoints."""

from fastapi import APIRouter, Query

from app.api.deps import CurrentUserDep, HistoryServiceDep
from app.api.tags import ApiTag
from app.schemas.history import SentimentHistoryResponse, ThesisHistoryItem

router = APIRouter(prefix="/history", tags=[ApiTag.HISTORY])


@router.get(
    "/{ticker}/sentiment",
    response_model=SentimentHistoryResponse,
    summary="Sentiment and mention history",
)
async def sentiment_history(
    ticker: str,
    service: HistoryServiceDep,
    current_user: CurrentUserDep,
    days: int = Query(default=90, ge=1, le=90),
) -> SentimentHistoryResponse:
    return await service.get_sentiment_history(ticker, days=days)


@router.get(
    "/{ticker}/thesis",
    response_model=list[ThesisHistoryItem],
    summary="Prior AI thesis history",
)
async def thesis_history(
    ticker: str,
    service: HistoryServiceDep,
    current_user: CurrentUserDep,
    days: int = Query(default=90, ge=1, le=90),
) -> list[ThesisHistoryItem]:
    return await service.get_thesis_history(ticker, days=days)
