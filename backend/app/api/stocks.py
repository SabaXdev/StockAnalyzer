"""Stock detail endpoints."""

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import CurrentUserDep, SessionDep, SettingsDep, SignalServiceDep, SynthesisServiceDep
from app.api.tags import ApiTag
from app.enums import SourceType
from app.schemas.errors import ErrorCode, ErrorResponse
from app.schemas.history import StockSynthesisRead
from app.schemas.item import FeedItemRead
from app.schemas.signal import StockDetail
from app.services.ingestion_service import IngestionService

router = APIRouter(prefix="/stocks", tags=[ApiTag.STOCKS])

_NOT_FOUND = {
    status.HTTP_404_NOT_FOUND: {"model": ErrorResponse},
}


@router.get(
    "/{ticker}",
    response_model=StockDetail,
    summary="Get aggregated signal and recent analyses for one ticker",
    responses=_NOT_FOUND,
)
async def get_stock_detail(
    ticker: str,
    service: SignalServiceDep,
    app_settings: SettingsDep,
    hours: int = Query(default=24, ge=1, le=2160, description="Look-back window in hours"),
) -> StockDetail:
    hours = min(hours, app_settings.max_signal_hours)
    detail = await service.get_stock_detail(ticker, hours=hours)
    if detail is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "detail": f"No recent analyses found for ticker {ticker.upper()}.",
                "code": ErrorCode.TICKER_NOT_FOUND.value,
            },
        )
    return detail


@router.get(
    "/{ticker}/synthesis",
    response_model=StockSynthesisRead,
    summary="Latest AI synthesis for a ticker",
    responses=_NOT_FOUND,
)
async def get_stock_synthesis(
    ticker: str,
    synthesis_service: SynthesisServiceDep,
) -> StockSynthesisRead:
    synthesis = await synthesis_service.get_latest(ticker)
    if synthesis is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "detail": f"No synthesis found for ticker {ticker.upper()}.",
                "code": ErrorCode.TICKER_NOT_FOUND.value,
            },
        )
    return StockSynthesisRead.from_model(synthesis)


@router.get(
    "/{ticker}/items",
    response_model=list[FeedItemRead],
    summary="Mixed-source feed items for a ticker",
)
async def list_stock_items(
    ticker: str,
    session: SessionDep,
    current_user: CurrentUserDep,
    app_settings: SettingsDep,
    hours: int = Query(default=24, ge=1, le=2160),
    source: SourceType | None = Query(default=None, description="Filter by source type"),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[FeedItemRead]:
    hours = min(hours, app_settings.max_signal_hours)
    items = await IngestionService(session).list_recent_for_ticker(
        ticker,
        hours=hours,
        source_type=source,
    )
    return [FeedItemRead.from_model(item) for item in items[:limit]]
