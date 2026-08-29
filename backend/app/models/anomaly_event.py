"""Detected market anomalies and AI explanations."""

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.enums import AnomalyTriggerType
from app.models.base import Base, TableName, enum_column, utc_timestamp_column


class AnomalyEvent(Base):
    __tablename__ = TableName.ANOMALY_EVENTS.value

    id: Mapped[int] = mapped_column(primary_key=True)
    ticker: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey(f"{TableName.USERS.value}.id", ondelete="SET NULL"),
        nullable=True,
    )
    trigger_type: Mapped[AnomalyTriggerType] = mapped_column(
        enum_column(AnomalyTriggerType, "anomaly_trigger_type"),
        nullable=False,
    )
    severity: Mapped[int] = mapped_column(Integer, nullable=False)
    price_change_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    volume_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    sources: Mapped[str | None] = mapped_column(Text, nullable=True)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = utc_timestamp_column()
