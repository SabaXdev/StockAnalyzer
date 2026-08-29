"""Platform pivot: users, watchlists, unified items, synthesis, anomalies.

Revision ID: 0002
Revises: 0001
Create Date: 2026-08-19

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ENUM_COLUMN_LENGTH = 32


def _enum(*values: str, name: str) -> sa.Enum:
    return sa.Enum(
        *values,
        name=name,
        native_enum=False,
        length=ENUM_COLUMN_LENGTH,
        create_constraint=True,
    )


SOURCE_TYPES = ("x", "news", "sec", "market", "ratings")
ITEM_SENTIMENTS = ("positive", "negative", "neutral", "mixed")
DIGEST_STATUSES = ("running", "completed", "failed")
ANOMALY_TRIGGERS = ("price_move", "volume_spike", "gap", "filing", "halt")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.String(length=256), nullable=False),
        sa.Column("timezone", sa.String(length=64), server_default="America/New_York", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )

    op.create_table(
        "user_settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("telegram_chat_id", sa.String(length=64), nullable=True),
        sa.Column("digest_time", sa.Time(), server_default="06:30:00", nullable=False),
        sa.Column("digest_enabled", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("anomaly_alerts_enabled", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_user_settings_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_settings")),
        sa.UniqueConstraint("user_id", name=op.f("uq_user_settings_user_id")),
    )

    op.create_table(
        "watchlist_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.String(length=16), nullable=False),
        sa.Column("company_name", sa.String(length=256), nullable=True),
        sa.Column("alert_threshold_pct", sa.Float(), server_default="3.0", nullable=False),
        sa.Column("alert_volume_multiplier", sa.Float(), server_default="3.0", nullable=False),
        sa.Column("gap_threshold_pct", sa.Float(), server_default="2.0", nullable=False),
        sa.Column("enabled_sources", sa.String(length=256), server_default="x,news,sec,market,ratings", nullable=False),
        sa.Column("active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_watchlist_items_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_watchlist_items")),
        sa.UniqueConstraint("user_id", "ticker", name="uq_watchlist_items_user_id_ticker"),
    )
    op.create_index(op.f("ix_watchlist_items_ticker"), "watchlist_items", ["ticker"], unique=False)
    op.create_index(op.f("ix_watchlist_items_user_id"), "watchlist_items", ["user_id"], unique=False)

    op.create_table(
        "items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source_type", _enum(*SOURCE_TYPES, name="source_type"), nullable=False),
        sa.Column("external_id", sa.String(length=256), nullable=False),
        sa.Column("ticker", sa.String(length=16), nullable=False),
        sa.Column("title", sa.String(length=512), nullable=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("url", sa.String(length=1024), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("post_id", sa.Integer(), nullable=True),
        sa.Column("raw_payload", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["post_id"], ["posts.id"], name=op.f("fk_items_post_id_posts"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_items")),
        sa.UniqueConstraint("source_type", "external_id", name="uq_items_source_type_external_id"),
    )
    op.create_index(op.f("ix_items_published_at"), "items", ["published_at"], unique=False)
    op.create_index(op.f("ix_items_ticker"), "items", ["ticker"], unique=False)

    op.create_table(
        "item_scores",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("item_id", sa.Integer(), nullable=False),
        sa.Column("relevance", sa.Integer(), nullable=False),
        sa.Column("sentiment", _enum(*ITEM_SENTIMENTS, name="item_sentiment"), nullable=False),
        sa.Column("importance", sa.Integer(), nullable=False),
        sa.Column("reasoning", sa.Text(), nullable=True),
        sa.Column("scored_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["item_id"], ["items.id"], name=op.f("fk_item_scores_item_id_items"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_item_scores")),
        sa.UniqueConstraint("item_id", name=op.f("uq_item_scores_item_id")),
    )

    op.create_table(
        "stock_syntheses",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.String(length=16), nullable=False),
        sa.Column("digest_date", sa.Date(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("short_view", sa.Text(), nullable=False),
        sa.Column("long_view", sa.Text(), nullable=False),
        sa.Column("thesis", sa.Text(), nullable=False),
        sa.Column("thesis_delta", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_syntheses")),
        sa.UniqueConstraint("ticker", "digest_date", name="uq_stock_syntheses_ticker_digest_date"),
    )
    op.create_index(op.f("ix_stock_syntheses_digest_date"), "stock_syntheses", ["digest_date"], unique=False)
    op.create_index(op.f("ix_stock_syntheses_ticker"), "stock_syntheses", ["ticker"], unique=False)

    op.create_table(
        "price_snapshots",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.String(length=16), nullable=False),
        sa.Column("snapshot_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("open", sa.Float(), nullable=True),
        sa.Column("high", sa.Float(), nullable=True),
        sa.Column("low", sa.Float(), nullable=True),
        sa.Column("close", sa.Float(), nullable=False),
        sa.Column("volume", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_price_snapshots")),
        sa.UniqueConstraint("ticker", "snapshot_at", name="uq_price_snapshots_ticker_snapshot_at"),
    )
    op.create_index(op.f("ix_price_snapshots_snapshot_at"), "price_snapshots", ["snapshot_at"], unique=False)
    op.create_index(op.f("ix_price_snapshots_ticker"), "price_snapshots", ["ticker"], unique=False)

    op.create_table(
        "mention_baselines",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.String(length=16), nullable=False),
        sa.Column("baseline_date", sa.Date(), nullable=False),
        sa.Column("mention_count", sa.Integer(), nullable=False),
        sa.Column("avg_daily_mentions", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_mention_baselines")),
        sa.UniqueConstraint("ticker", "baseline_date", name="uq_mention_baselines_ticker_date"),
    )
    op.create_index(op.f("ix_mention_baselines_ticker"), "mention_baselines", ["ticker"], unique=False)

    op.create_table(
        "anomaly_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.String(length=16), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("trigger_type", _enum(*ANOMALY_TRIGGERS, name="anomaly_trigger_type"), nullable=False),
        sa.Column("severity", sa.Integer(), nullable=False),
        sa.Column("price_change_pct", sa.Float(), nullable=True),
        sa.Column("volume_ratio", sa.Float(), nullable=True),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("sources", sa.Text(), nullable=True),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_anomaly_events_user_id_users"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_anomaly_events")),
    )
    op.create_index(op.f("ix_anomaly_events_detected_at"), "anomaly_events", ["detected_at"], unique=False)
    op.create_index(op.f("ix_anomaly_events_ticker"), "anomaly_events", ["ticker"], unique=False)

    op.create_table(
        "digest_runs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", _enum(*DIGEST_STATUSES, name="digest_run_status"), nullable=False),
        sa.Column("items_collected", sa.Integer(), server_default="0", nullable=False),
        sa.Column("syntheses_created", sa.Integer(), server_default="0", nullable=False),
        sa.Column("errors", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_digest_runs")),
    )


def downgrade() -> None:
    op.drop_table("digest_runs")
    op.drop_index(op.f("ix_anomaly_events_ticker"), table_name="anomaly_events")
    op.drop_index(op.f("ix_anomaly_events_detected_at"), table_name="anomaly_events")
    op.drop_table("anomaly_events")
    op.drop_index(op.f("ix_mention_baselines_ticker"), table_name="mention_baselines")
    op.drop_table("mention_baselines")
    op.drop_index(op.f("ix_price_snapshots_ticker"), table_name="price_snapshots")
    op.drop_index(op.f("ix_price_snapshots_snapshot_at"), table_name="price_snapshots")
    op.drop_table("price_snapshots")
    op.drop_index(op.f("ix_stock_syntheses_ticker"), table_name="stock_syntheses")
    op.drop_index(op.f("ix_stock_syntheses_digest_date"), table_name="stock_syntheses")
    op.drop_table("stock_syntheses")
    op.drop_table("item_scores")
    op.drop_index(op.f("ix_items_ticker"), table_name="items")
    op.drop_index(op.f("ix_items_published_at"), table_name="items")
    op.drop_table("items")
    op.drop_index(op.f("ix_watchlist_items_user_id"), table_name="watchlist_items")
    op.drop_index(op.f("ix_watchlist_items_ticker"), table_name="watchlist_items")
    op.drop_table("watchlist_items")
    op.drop_table("user_settings")
    op.drop_table("users")
