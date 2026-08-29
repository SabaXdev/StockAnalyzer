"""Per-user notification and digest preferences."""

from datetime import datetime, time

from sqlalchemy import ForeignKey, String, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TableName, TimestampMixin, updated_at_column


class UserSettings(TimestampMixin, Base):
    __tablename__ = TableName.USER_SETTINGS.value

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey(f"{TableName.USERS.value}.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    telegram_chat_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    digest_time: Mapped[time] = mapped_column(Time, server_default="06:30:00", nullable=False)
    digest_enabled: Mapped[bool] = mapped_column(server_default="true", nullable=False)
    anomaly_alerts_enabled: Mapped[bool] = mapped_column(server_default="true", nullable=False)
    updated_at: Mapped[datetime] = updated_at_column()

    user: Mapped["User"] = relationship(back_populates="settings")


from app.models.user import User  # noqa: E402
