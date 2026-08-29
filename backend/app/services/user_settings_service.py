"""User settings management."""

from datetime import time

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import UserSettings
from app.schemas.user_settings import UserSettingsUpdate


class UserSettingsService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_or_create(self, user_id: int) -> UserSettings:
        settings = await self._session.scalar(
            select(UserSettings).where(UserSettings.user_id == user_id)
        )
        if settings is None:
            settings = UserSettings(user_id=user_id)
            self._session.add(settings)
            await self._session.commit()
            await self._session.refresh(settings)
        return settings

    async def update(self, user_id: int, payload: UserSettingsUpdate) -> UserSettings:
        settings = await self.get_or_create(user_id)
        data = payload.model_dump(exclude_unset=True)
        if "digest_time" in data and data["digest_time"] is not None:
            parts = data["digest_time"].split(":")
            data["digest_time"] = time(int(parts[0]), int(parts[1]))
        for key, value in data.items():
            setattr(settings, key, value)
        await self._session.commit()
        await self._session.refresh(settings)
        return settings

    async def list_digest_subscribers(self) -> list[tuple[int, UserSettings]]:
        rows = await self._session.scalars(
            select(UserSettings).where(
                UserSettings.digest_enabled.is_(True),
                UserSettings.telegram_chat_id.is_not(None),
            )
        )
        return [(settings.user_id, settings) for settings in rows]

    async def list_anomaly_subscribers(self) -> list[tuple[int, UserSettings]]:
        rows = await self._session.scalars(
            select(UserSettings).where(
                UserSettings.anomaly_alerts_enabled.is_(True),
                UserSettings.telegram_chat_id.is_not(None),
            )
        )
        return [(settings.user_id, settings) for settings in rows]
