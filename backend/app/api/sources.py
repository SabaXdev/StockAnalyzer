"""Monitored X account endpoints."""

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import SourceServiceDep
from app.api.tags import ApiTag
from app.schemas.errors import ErrorCode, ErrorResponse
from app.schemas.source import SourceCreate, SourceRead, SourceUpdate
from app.services.source_service import SourceServiceError

router = APIRouter(prefix="/sources", tags=[ApiTag.SOURCES])

_NOT_FOUND = {
    status.HTTP_404_NOT_FOUND: {"model": ErrorResponse},
}
_CONFLICT = {
    status.HTTP_409_CONFLICT: {"model": ErrorResponse},
}


@router.get("", response_model=list[SourceRead], summary="List monitored sources")
async def list_sources(
    service: SourceServiceDep,
    active: bool | None = Query(default=None, description="Filter by active status"),
) -> list[SourceRead]:
    sources = await service.list_sources(active=active)
    return [SourceRead.model_validate(source) for source in sources]


@router.post(
    "",
    response_model=SourceRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a monitored source",
    responses=_CONFLICT,
)
async def create_source(payload: SourceCreate, service: SourceServiceDep) -> SourceRead:
    try:
        source = await service.create(payload)
    except SourceServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"detail": exc.message, "code": exc.code.value},
        ) from exc
    return SourceRead.model_validate(source)


@router.patch(
    "/{source_id}",
    response_model=SourceRead,
    summary="Update or reactivate a source",
    responses=_NOT_FOUND | _CONFLICT,
)
async def update_source(
    source_id: int,
    payload: SourceUpdate,
    service: SourceServiceDep,
) -> SourceRead:
    source = await service.get_by_id(source_id)
    if source is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"detail": "Source not found.", "code": ErrorCode.SOURCE_NOT_FOUND.value},
        )

    try:
        updated = await service.update(source, payload)
    except SourceServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"detail": exc.message, "code": exc.code.value},
        ) from exc
    return SourceRead.model_validate(updated)


@router.delete(
    "/{source_id}",
    response_model=SourceRead,
    summary="Soft-deactivate a source",
    responses=_NOT_FOUND,
)
async def deactivate_source(source_id: int, service: SourceServiceDep) -> SourceRead:
    """Historical posts are preserved; the source is marked inactive."""
    source = await service.get_by_id(source_id)
    if source is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"detail": "Source not found.", "code": ErrorCode.SOURCE_NOT_FOUND.value},
        )

    deactivated = await service.deactivate(source)
    return SourceRead.model_validate(deactivated)
