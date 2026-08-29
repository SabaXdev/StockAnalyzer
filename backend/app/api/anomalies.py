"""Anomaly event endpoints."""

from fastapi import APIRouter, Query

from app.api.deps import AnomalyServiceDep, CurrentUserDep
from app.api.tags import ApiTag
from app.schemas.history import AnomalyEventRead

router = APIRouter(prefix="/anomalies", tags=[ApiTag.ANOMALIES])


@router.get("", response_model=list[AnomalyEventRead], summary="Recent anomaly alerts for your watchlist")
async def list_anomalies(
    service: AnomalyServiceDep,
    current_user: CurrentUserDep,
    limit: int = Query(default=50, ge=1, le=200),
) -> list[AnomalyEventRead]:
    events = await service.list_recent_for_user(current_user.id, limit=limit)
    return [AnomalyEventRead.from_model(event) for event in events]


@router.post("/check", response_model=list[AnomalyEventRead], summary="Run anomaly check now (ignores market hours)")
async def run_anomaly_check(
    service: AnomalyServiceDep,
    current_user: CurrentUserDep,
) -> list[AnomalyEventRead]:
    events = await service.run_check(force=True)
    filtered = await service.list_recent_for_user(current_user.id, limit=50)
    if events:
        tickers = {event.ticker for event in events}
        filtered = [event for event in filtered if event.ticker in tickers] or filtered
    return [AnomalyEventRead.from_model(event) for event in filtered[:50]]
