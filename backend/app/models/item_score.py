"""AI Layer 1 scores for normalized items."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import ItemSentiment
from app.models.base import Base, TableName, enum_column, utc_timestamp_column


class ItemScore(Base):
    __tablename__ = TableName.ITEM_SCORES.value

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(
        ForeignKey(f"{TableName.ITEMS.value}.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    relevance: Mapped[int] = mapped_column(Integer, nullable=False)
    sentiment: Mapped[ItemSentiment] = mapped_column(
        enum_column(ItemSentiment, "item_sentiment"),
        nullable=False,
    )
    importance: Mapped[int] = mapped_column(Integer, nullable=False)
    reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    scored_at: Mapped[datetime] = utc_timestamp_column()

    item: Mapped["Item"] = relationship(back_populates="score")


from app.models.item import Item  # noqa: E402
