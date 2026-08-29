"""Audit log for daily digest pipeline runs."""

from datetime import datetime

from sqlalchemy import DateTime, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.enums import DigestRunStatus
from app.models.base import Base, TableName, enum_column, utc_timestamp_column


class DigestRun(Base):
    __tablename__ = TableName.DIGEST_RUNS.value

    id: Mapped[int] = mapped_column(primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[DigestRunStatus] = mapped_column(
        enum_column(DigestRunStatus, "digest_run_status"),
        nullable=False,
    )
    items_collected: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    syntheses_created: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    errors: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = utc_timestamp_column()
