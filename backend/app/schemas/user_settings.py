"""User settings API schemas."""

from pydantic import BaseModel, Field


class UserSettingsRead(BaseModel):
    telegram_chat_id: str | None
    digest_time: str
    digest_enabled: bool
    anomaly_alerts_enabled: bool

    model_config = {"from_attributes": True}

    @classmethod
    def from_model(cls, settings: object) -> "UserSettingsRead":
        digest_time = getattr(settings, "digest_time")
        return cls(
            telegram_chat_id=getattr(settings, "telegram_chat_id"),
            digest_time=digest_time.strftime("%H:%M") if digest_time else "06:30",
            digest_enabled=getattr(settings, "digest_enabled"),
            anomaly_alerts_enabled=getattr(settings, "anomaly_alerts_enabled"),
        )


class UserSettingsUpdate(BaseModel):
    telegram_chat_id: str | None = None
    digest_time: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    digest_enabled: bool | None = None
    anomaly_alerts_enabled: bool | None = None
