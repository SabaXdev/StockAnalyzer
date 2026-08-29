"""Rolling mention count baselines per ticker."""

from datetime import date, datetime

from sqlalchemy import Date, Float, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TableName, utc_timestamp_column


class MentionBaseline(Base):
    __tablename__ = TableName.MENTION_BASELINES.value
    __table_args__ = (
        UniqueConstraint("ticker", "baseline_date", name="uq_mention_baselines_ticker_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    ticker: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    baseline_date: Mapped[date] = mapped_column(Date, nullable=False)
    mention_count: Mapped[int] = mapped_column(Integer, nullable=False)
    avg_daily_mentions: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = utc_timestamp_column()
