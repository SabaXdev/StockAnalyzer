"""Normalized feed items from all collectors."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import SourceType
from app.models.base import Base, TableName, TimestampMixin, enum_column


class Item(TimestampMixin, Base):
    __tablename__ = TableName.ITEMS.value
    __table_args__ = (
        UniqueConstraint("source_type", "external_id", name="uq_items_source_type_external_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source_type: Mapped[SourceType] = mapped_column(enum_column(SourceType, "source_type"), nullable=False)
    external_id: Mapped[str] = mapped_column(String(256), nullable=False)
    ticker: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    post_id: Mapped[int | None] = mapped_column(
        ForeignKey(f"{TableName.POSTS.value}.id", ondelete="SET NULL"),
        nullable=True,
    )
    raw_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    score: Mapped["ItemScore | None"] = relationship(
        back_populates="item",
        uselist=False,
        cascade="all, delete-orphan",
    )


from app.models.item_score import ItemScore  # noqa: E402
