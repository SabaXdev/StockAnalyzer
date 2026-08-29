"""Digest pipeline status endpoints."""

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import CurrentUserDep, DigestServiceDep, SynthesisServiceDep
from app.api.tags import ApiTag
from app.schemas.errors import ErrorCode, ErrorResponse
from app.schemas.history import DigestRunRead, StockSynthesisRead

router = APIRouter(prefix="/digest", tags=[ApiTag.DIGEST])

_NOT_FOUND = {status.HTTP_404_NOT_FOUND: {"model": ErrorResponse}}


@router.get("/latest", response_model=DigestRunRead | None, summary="Latest digest run status")
async def latest_digest(service: DigestServiceDep, current_user: CurrentUserDep) -> DigestRunRead | None:
    run = await service.get_latest_run()
    return DigestRunRead.from_model(run) if run else None


@router.get("/runs", response_model=list[DigestRunRead], summary="Recent digest run history")
async def list_digest_runs(
    service: DigestServiceDep,
    current_user: CurrentUserDep,
    limit: int = Query(default=20, ge=1, le=100),
) -> list[DigestRunRead]:
    runs = await service.list_recent_runs(limit=limit)
    return [DigestRunRead.from_model(run) for run in runs]


@router.post("/run", response_model=DigestRunRead, summary="Trigger daily digest manually")
async def run_digest(service: DigestServiceDep, current_user: CurrentUserDep) -> DigestRunRead:
    run = await service.run_daily_digest()
    return DigestRunRead.from_model(run)


@router.get(
    "/synthesis/{ticker}",
    response_model=StockSynthesisRead,
    summary="Latest AI synthesis for a ticker",
    responses=_NOT_FOUND,
)
async def get_synthesis(
    ticker: str,
    synthesis_service: SynthesisServiceDep,
    current_user: CurrentUserDep,
) -> StockSynthesisRead:
    synthesis = await synthesis_service.get_latest(ticker)
    if synthesis is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"detail": "No synthesis found.", "code": ErrorCode.TICKER_NOT_FOUND.value},
        )
    return StockSynthesisRead.from_model(synthesis)
