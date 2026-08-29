"""Initial schema: sources, posts, stock_analyses.

Revision ID: 0001
Revises:
Create Date: 2026-08-04

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SENTIMENTS = ("bullish", "bearish", "neutral", "unclear")
INFORMATION_TYPES = (
    "fact",
    "news",
    "opinion",
    "prediction",
    "rumor",
    "speculation",
    "analysis",
    "other",
)
EVIDENCE_QUALITIES = ("high", "medium", "low", "unknown")
TIME_HORIZONS = ("short_term", "medium_term", "long_term", "unknown")


ENUM_COLUMN_LENGTH = 32


def _enum(*values: str, name: str) -> sa.Enum:
    """Values are inlined so future enum changes never rewrite this migration."""
    return sa.Enum(
        *values,
        name=name,
        native_enum=False,
        length=ENUM_COLUMN_LENGTH,
        create_constraint=True,
    )


def upgrade() -> None:
    op.create_table(
        "sources",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("display_name", sa.String(length=128), nullable=True),
        sa.Column("x_user_id", sa.String(length=64), nullable=True),
        sa.Column("active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sources")),
        sa.UniqueConstraint("x_user_id", name=op.f("uq_sources_x_user_id")),
    )
    op.create_index(op.f("ix_sources_username"), "sources", ["username"], unique=True)

    op.create_table(
        "posts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=False),
        sa.Column("x_post_id", sa.String(length=64), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("post_url", sa.String(length=512), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("collected_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["sources.id"],
            name=op.f("fk_posts_source_id_sources"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_posts")),
    )
    op.create_index(op.f("ix_posts_published_at"), "posts", ["published_at"], unique=False)
    op.create_index(op.f("ix_posts_source_id"), "posts", ["source_id"], unique=False)
    op.create_index(op.f("ix_posts_x_post_id"), "posts", ["x_post_id"], unique=True)

    op.create_table(
        "stock_analyses",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("post_id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.String(length=16), nullable=False),
        sa.Column("company_name", sa.String(length=256), nullable=False),
        sa.Column("relevant", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("sentiment", _enum(*SENTIMENTS, name="sentiment"), nullable=False),
        sa.Column("confidence", sa.Integer(), nullable=False),
        sa.Column(
            "information_type",
            _enum(*INFORMATION_TYPES, name="information_type"),
            nullable=False,
        ),
        sa.Column(
            "evidence_quality",
            _enum(*EVIDENCE_QUALITIES, name="evidence_quality"),
            nullable=False,
        ),
        sa.Column("time_horizon", _enum(*TIME_HORIZONS, name="time_horizon"), nullable=False),
        sa.Column("claim", sa.Text(), nullable=False),
        sa.Column("evidence_in_post", sa.Text(), nullable=True),
        sa.Column("potential_impact", sa.Text(), nullable=True),
        sa.Column("reasoning", sa.Text(), nullable=True),
        sa.Column("caveat", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "confidence >= 0 AND confidence <= 100",
            name=op.f("ck_stock_analyses_confidence_range"),
        ),
        sa.ForeignKeyConstraint(
            ["post_id"],
            ["posts.id"],
            name=op.f("fk_stock_analyses_post_id_posts"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_analyses")),
    )
    op.create_index(op.f("ix_stock_analyses_post_id"), "stock_analyses", ["post_id"], unique=False)
    op.create_index(op.f("ix_stock_analyses_sentiment"), "stock_analyses", ["sentiment"], unique=False)
    op.create_index(op.f("ix_stock_analyses_ticker"), "stock_analyses", ["ticker"], unique=False)


def downgrade() -> None:
    op.drop_table("stock_analyses")
    op.drop_table("posts")
    op.drop_table("sources")
