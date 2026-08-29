"""Declarative base, shared column helpers and table naming."""

from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum as SAEnum, MetaData, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class TableName(StrEnum):
    """Single source of truth for table names and foreign key targets."""

    SOURCES = "sources"
    POSTS = "posts"
    STOCK_ANALYSES = "stock_analyses"
    USERS = "users"
    USER_SETTINGS = "user_settings"
    WATCHLIST_ITEMS = "watchlist_items"
    ITEMS = "items"
    ITEM_SCORES = "item_scores"
    STOCK_SYNTHESES = "stock_syntheses"
    PRICE_SNAPSHOTS = "price_snapshots"
    MENTION_BASELINES = "mention_baselines"
    ANOMALY_EVENTS = "anomaly_events"
    DIGEST_RUNS = "digest_runs"

    def column(self, name: str) -> str:
        return f"{self.value}.{name}"


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def utc_timestamp_column(**kwargs: object) -> Mapped[datetime]:
    return mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        **kwargs,  # type: ignore[arg-type]
    )


def updated_at_column() -> Mapped[datetime]:
    """ORM-maintained updated_at; uses a callable so SQLite tests get real datetimes."""
    return mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=lambda: datetime.now(tz=UTC),
        nullable=False,
    )


ENUM_COLUMN_LENGTH = 32


def enum_column(enum_type: type[StrEnum], name: str) -> SAEnum:
    """Portable enum column: stored as VARCHAR with a CHECK constraint.

    Avoids native database enum types so values can evolve without a type
    migration and so the schema also works on SQLite in tests. The fixed length
    leaves room for new values without an ALTER COLUMN.
    """
    return SAEnum(
        enum_type,
        name=name,
        native_enum=False,
        length=ENUM_COLUMN_LENGTH,
        create_constraint=True,
        validate_strings=True,
        values_callable=lambda enum_cls: [member.value for member in enum_cls],
    )


class TimestampMixin:
    created_at: Mapped[datetime] = utc_timestamp_column()
