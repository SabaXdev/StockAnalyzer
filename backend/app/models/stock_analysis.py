"""AI analysis of one company mentioned in one post.

A single post can mention several companies, so there is one row per company.
"""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import ConfidenceBound, EvidenceQuality, InformationType, Sentiment, TimeHorizon
from app.models.base import Base, TableName, TimestampMixin, enum_column

if TYPE_CHECKING:
    from app.models.post import Post

_CONFIDENCE_RANGE = CheckConstraint(
    f"confidence >= {ConfidenceBound.MIN.value} AND confidence <= {ConfidenceBound.MAX.value}",
    name="confidence_range",
)


class StockAnalysis(Base, TimestampMixin):
    __tablename__ = TableName.STOCK_ANALYSES.value
    __table_args__ = (_CONFIDENCE_RANGE,)

    id: Mapped[int] = mapped_column(primary_key=True)
    post_id: Mapped[int] = mapped_column(
        ForeignKey(TableName.POSTS.column("id"), ondelete="CASCADE"),
        index=True,
    )

    ticker: Mapped[str] = mapped_column(String(16), index=True)
    company_name: Mapped[str] = mapped_column(String(256))
    relevant: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)

    sentiment: Mapped[Sentiment] = mapped_column(enum_column(Sentiment, "sentiment"), index=True)
    confidence: Mapped[int] = mapped_column(Integer, default=ConfidenceBound.MIN.value)
    information_type: Mapped[InformationType] = mapped_column(
        enum_column(InformationType, "information_type")
    )
    evidence_quality: Mapped[EvidenceQuality] = mapped_column(
        enum_column(EvidenceQuality, "evidence_quality")
    )
    time_horizon: Mapped[TimeHorizon] = mapped_column(enum_column(TimeHorizon, "time_horizon"))

    claim: Mapped[str] = mapped_column(Text)
    evidence_in_post: Mapped[str | None] = mapped_column(Text)
    potential_impact: Mapped[str | None] = mapped_column(Text)
    reasoning: Mapped[str | None] = mapped_column(Text)
    caveat: Mapped[str | None] = mapped_column(Text)

    post: Mapped["Post"] = relationship(back_populates="analyses")

    def __repr__(self) -> str:
        return f"<StockAnalysis id={self.id} ticker={self.ticker!r} sentiment={self.sentiment}>"
