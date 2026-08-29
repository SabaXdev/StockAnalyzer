"""Pydantic schemas for aggregated stock signals."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.enums import EvidenceQuality, InformationType, Sentiment, TimeHorizon


class AggregatedSignal(BaseModel):
    """Roll-up of recent analyses for one ticker."""

    ticker: str
    company_name: str
    sentiment: Sentiment
    signal_strength: int = Field(ge=0, le=100)
    mentions: int = Field(ge=0)
    bullish_mentions: int = Field(ge=0)
    neutral_mentions: int = Field(ge=0)
    bearish_mentions: int = Field(ge=0)


class StockAnalysisItem(BaseModel):
    """One analysis with the source post context for the stock detail page."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    source: str
    post_text: str
    post_url: str | None
    published_at: datetime
    claim: str
    sentiment: Sentiment
    confidence: int
    information_type: InformationType
    evidence_quality: EvidenceQuality
    time_horizon: TimeHorizon
    potential_impact: str | None
    reasoning: str | None
    caveat: str | None


class StockDetail(AggregatedSignal):
    """Aggregated signal plus the individual analyses that produced it."""

    analyses: list[StockAnalysisItem] = Field(default_factory=list)
