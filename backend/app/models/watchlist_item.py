"""User watchlist tickers with per-stock alert thresholds."""

from datetime import datetime

from sqlalchemy import Float, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TableName, TimestampMixin, updated_at_column


class WatchlistItem(TimestampMixin, Base):
    __tablename__ = TableName.WATCHLIST_ITEMS.value
    __table_args__ = (
        UniqueConstraint("user_id", "ticker", name="uq_watchlist_items_user_id_ticker"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey(f"{TableName.USERS.value}.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    ticker: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    company_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    alert_threshold_pct: Mapped[float] = mapped_column(Float, server_default="3.0", nullable=False)
    alert_volume_multiplier: Mapped[float] = mapped_column(Float, server_default="3.0", nullable=False)
    gap_threshold_pct: Mapped[float] = mapped_column(Float, server_default="2.0", nullable=False)
    enabled_sources: Mapped[str] = mapped_column(
        String(256),
        server_default="x,news,sec,market,ratings",
        nullable=False,
    )
    active: Mapped[bool] = mapped_column(server_default="true", nullable=False)
    updated_at: Mapped[datetime] = updated_at_column()

    user: Mapped["User"] = relationship(back_populates="watchlist_items")


from app.models.user import User  # noqa: E402
