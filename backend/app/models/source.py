"""An X/Twitter account that is monitored for stock-related information."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TableName, TimestampMixin, utc_timestamp_column

if TYPE_CHECKING:
    from app.models.post import Post


class Source(Base, TimestampMixin):
    __tablename__ = TableName.SOURCES.value

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    display_name: Mapped[str | None] = mapped_column(String(128))
    x_user_id: Mapped[str | None] = mapped_column(String(64), unique=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)
    updated_at: Mapped[datetime] = utc_timestamp_column(onupdate=func.now())

    posts: Mapped[list["Post"]] = relationship(back_populates="source", cascade="save-update")

    def __repr__(self) -> str:
        return f"<Source id={self.id} username={self.username!r} active={self.active}>"
