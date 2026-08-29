"""Source persistence and soft-deactivation logic."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Source
from app.schemas.errors import ErrorCode
from app.schemas.source import SourceCreate, SourceUpdate
from app.services.common import normalize_username


class SourceServiceError(Exception):
    def __init__(self, code: ErrorCode, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


class SourceService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_sources(self, *, active: bool | None = None) -> list[Source]:
        statement = select(Source).order_by(Source.username.asc())
        if active is not None:
            statement = statement.where(Source.active.is_(active))
        return list(await self._session.scalars(statement))

    async def get_by_id(self, source_id: int) -> Source | None:
        return await self._session.get(Source, source_id)

    async def get_by_username(self, username: str) -> Source | None:
        normalized = normalize_username(username)
        return await self._session.scalar(select(Source).where(Source.username == normalized))

    async def create(self, payload: SourceCreate) -> Source:
        source = Source(
            username=normalize_username(payload.username),
            display_name=payload.display_name,
            x_user_id=payload.x_user_id,
            active=payload.active,
        )
        self._session.add(source)
        try:
            await self._session.commit()
        except IntegrityError as exc:
            await self._session.rollback()
            raise self._translate_integrity_error(exc) from exc

        await self._session.refresh(source)
        return source

    async def update(self, source: Source, payload: SourceUpdate) -> Source:
        if payload.display_name is not None:
            source.display_name = payload.display_name
        if payload.x_user_id is not None:
            source.x_user_id = payload.x_user_id
        if payload.active is not None:
            source.active = payload.active

        source.updated_at = datetime.now(tz=UTC)

        try:
            await self._session.commit()
        except IntegrityError as exc:
            await self._session.rollback()
            raise self._translate_integrity_error(exc) from exc

        await self._session.refresh(source)
        return source

    async def deactivate(self, source: Source) -> Source:
        source.active = False
        source.updated_at = datetime.now(tz=UTC)
        await self._session.commit()
        await self._session.refresh(source)
        return source

    def _translate_integrity_error(self, exc: IntegrityError) -> SourceServiceError:
        message = str(exc.orig).lower() if exc.orig else str(exc).lower()
        if "username" in message:
            return SourceServiceError(ErrorCode.DUPLICATE_USERNAME, "Username already exists.")
        if "x_user_id" in message:
            return SourceServiceError(ErrorCode.DUPLICATE_X_USER_ID, "X user id already exists.")
        return SourceServiceError(ErrorCode.DUPLICATE_USERNAME, "Source already exists.")
