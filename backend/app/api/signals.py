"""Aggregated stock signal endpoints."""

from fastapi import APIRouter, Query

from app.api.deps import SettingsDep, SignalServiceDep
from app.api.tags import ApiTag
from app.schemas.signal import AggregatedSignal

router = APIRouter(prefix="/signals", tags=[ApiTag.SIGNALS])


@router.get(
    "",
    response_model=list[AggregatedSignal],
    summary="List aggregated signals for recently mentioned stocks",
)
async def list_signals(
    service: SignalServiceDep,
    app_settings: SettingsDep,
    hours: int = Query(default=24, ge=1, le=2160, description="Look-back window in hours"),
    limit: int = Query(default=50, ge=1, le=200, description="Maximum number of tickers"),
) -> list[AggregatedSignal]:
    """Roll up recent analyses per ticker using a deterministic weighted score."""
    hours = min(hours, app_settings.max_signal_hours)
    return await service.list_signals(hours=hours, limit=limit)
