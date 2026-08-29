"""Watchlist CRUD scoped to the authenticated user."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import WatchlistItem
from app.schemas.errors import ErrorCode
from app.schemas.watchlist import WatchlistItemCreate, WatchlistItemUpdate
from app.services.common import normalize_ticker


class WatchlistServiceError(Exception):
    def __init__(self, code: ErrorCode, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


class WatchlistService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_items(self, user_id: int, *, active: bool | None = None) -> list[WatchlistItem]:
        statement = select(WatchlistItem).where(WatchlistItem.user_id == user_id)
        if active is not None:
            statement = statement.where(WatchlistItem.active.is_(active))
        statement = statement.order_by(WatchlistItem.ticker)
        return list(await self._session.scalars(statement))

    async def get_by_id(self, user_id: int, item_id: int) -> WatchlistItem | None:
        return await self._session.scalar(
            select(WatchlistItem).where(
                WatchlistItem.id == item_id,
                WatchlistItem.user_id == user_id,
            )
        )

    async def create(self, user_id: int, payload: WatchlistItemCreate) -> WatchlistItem:
        ticker = normalize_ticker(payload.ticker)
        existing = await self._session.scalar(
            select(WatchlistItem).where(
                WatchlistItem.user_id == user_id,
                WatchlistItem.ticker == ticker,
            )
        )
        if existing is not None:
            raise WatchlistServiceError(ErrorCode.DUPLICATE_TICKER, f"{ticker} is already on your watchlist.")

        item = WatchlistItem(
            user_id=user_id,
            ticker=ticker,
            company_name=payload.company_name,
            alert_threshold_pct=payload.alert_threshold_pct,
            alert_volume_multiplier=payload.alert_volume_multiplier,
            gap_threshold_pct=payload.gap_threshold_pct,
            enabled_sources=",".join(payload.enabled_sources),
            active=payload.active,
        )
        self._session.add(item)
        await self._session.commit()
        await self._session.refresh(item)
        return item

    async def update(
        self,
        item: WatchlistItem,
        payload: WatchlistItemUpdate,
    ) -> WatchlistItem:
        data = payload.model_dump(exclude_unset=True)
        if "enabled_sources" in data and data["enabled_sources"] is not None:
            data["enabled_sources"] = ",".join(data["enabled_sources"])
        for key, value in data.items():
            setattr(item, key, value)
        await self._session.commit()
        await self._session.refresh(item)
        return item

    async def delete(self, item: WatchlistItem) -> None:
        await self._session.delete(item)
        await self._session.commit()

    async def list_active_tickers(self) -> list[str]:
        """Union of all active watchlist tickers across users."""
        rows = await self._session.scalars(
            select(WatchlistItem.ticker).where(WatchlistItem.active.is_(True)).distinct()
        )
        return sorted({normalize_ticker(ticker) for ticker in rows})

    async def list_tickers_for_user(self, user_id: int) -> list[str]:
        rows = await self._session.scalars(
            select(WatchlistItem.ticker).where(
                WatchlistItem.user_id == user_id,
                WatchlistItem.active.is_(True),
            )
        )
        return sorted({normalize_ticker(ticker) for ticker in rows})
