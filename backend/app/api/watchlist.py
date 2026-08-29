"""User watchlist endpoints."""

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import CurrentUserDep, WatchlistServiceDep
from app.api.tags import ApiTag
from app.schemas.errors import ErrorCode, ErrorResponse
from app.schemas.watchlist import WatchlistItemCreate, WatchlistItemRead, WatchlistItemUpdate
from app.services.watchlist_service import WatchlistServiceError

router = APIRouter(prefix="/watchlist", tags=[ApiTag.WATCHLIST])

_NOT_FOUND = {status.HTTP_404_NOT_FOUND: {"model": ErrorResponse}}
_CONFLICT = {status.HTTP_409_CONFLICT: {"model": ErrorResponse}}


@router.get("", response_model=list[WatchlistItemRead], summary="List watchlist tickers")
async def list_watchlist(
    service: WatchlistServiceDep,
    current_user: CurrentUserDep,
    active: bool | None = Query(default=None),
) -> list[WatchlistItemRead]:
    items = await service.list_items(current_user.id, active=active)
    return [WatchlistItemRead.from_model(item) for item in items]


@router.post(
    "",
    response_model=WatchlistItemRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a ticker to the watchlist",
    responses=_CONFLICT,
)
async def create_watchlist_item(
    payload: WatchlistItemCreate,
    service: WatchlistServiceDep,
    current_user: CurrentUserDep,
) -> WatchlistItemRead:
    try:
        item = await service.create(current_user.id, payload)
    except WatchlistServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"detail": exc.message, "code": exc.code.value},
        ) from exc
    return WatchlistItemRead.from_model(item)


@router.patch(
    "/{item_id}",
    response_model=WatchlistItemRead,
    summary="Update watchlist item settings",
    responses=_NOT_FOUND,
)
async def update_watchlist_item(
    item_id: int,
    payload: WatchlistItemUpdate,
    service: WatchlistServiceDep,
    current_user: CurrentUserDep,
) -> WatchlistItemRead:
    item = await service.get_by_id(current_user.id, item_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"detail": "Watchlist item not found.", "code": ErrorCode.WATCHLIST_ITEM_NOT_FOUND.value},
        )
    updated = await service.update(item, payload)
    return WatchlistItemRead.from_model(updated)


@router.delete(
    "/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a ticker from the watchlist",
    responses=_NOT_FOUND,
)
async def delete_watchlist_item(
    item_id: int,
    service: WatchlistServiceDep,
    current_user: CurrentUserDep,
) -> None:
    item = await service.get_by_id(current_user.id, item_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"detail": "Watchlist item not found.", "code": ErrorCode.WATCHLIST_ITEM_NOT_FOUND.value},
        )
    await service.delete(item)
