"""A raw X post. The original text is stored verbatim and never overwritten."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TableName, TimestampMixin, utc_timestamp_column

if TYPE_CHECKING:
    from app.models.source import Source
    from app.models.stock_analysis import StockAnalysis


class Post(Base, TimestampMixin):
    __tablename__ = TableName.POSTS.value

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(
        ForeignKey(TableName.SOURCES.column("id"), ondelete="RESTRICT"),
        index=True,
    )
    x_post_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    text: Mapped[str] = mapped_column(Text)
    post_url: Mapped[str | None] = mapped_column(String(512))
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    collected_at: Mapped[datetime] = utc_timestamp_column()

    source: Mapped["Source"] = relationship(back_populates="posts")
    analyses: Mapped[list["StockAnalysis"]] = relationship(
        back_populates="post",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Post id={self.id} x_post_id={self.x_post_id!r}>"
