"""AI Layer 2 per-stock daily synthesis."""

from datetime import date, datetime

from sqlalchemy import Date, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TableName, TimestampMixin, updated_at_column


class StockSynthesis(TimestampMixin, Base):
    __tablename__ = TableName.STOCK_SYNTHESES.value
    __table_args__ = (
        UniqueConstraint("ticker", "digest_date", name="uq_stock_syntheses_ticker_digest_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    ticker: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    digest_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    short_view: Mapped[str] = mapped_column(Text, nullable=False)
    long_view: Mapped[str] = mapped_column(Text, nullable=False)
    thesis: Mapped[str] = mapped_column(Text, nullable=False)
    thesis_delta: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = updated_at_column()
