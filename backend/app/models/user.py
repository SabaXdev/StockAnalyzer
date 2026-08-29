"""Registered user accounts."""

from datetime import datetime

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TableName, TimestampMixin, updated_at_column


class User(TimestampMixin, Base):
    __tablename__ = TableName.USERS.value

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), server_default="America/New_York", nullable=False)
    updated_at: Mapped[datetime] = updated_at_column()

    settings: Mapped["UserSettings | None"] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    watchlist_items: Mapped[list["WatchlistItem"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


from app.models.user_settings import UserSettings  # noqa: E402
from app.models.watchlist_item import WatchlistItem  # noqa: E402
