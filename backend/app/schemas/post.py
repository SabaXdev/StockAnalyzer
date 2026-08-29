"""Pydantic schemas for post endpoints."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.enums import EvidenceQuality, InformationType, Sentiment, TimeHorizon


class PostAnalysisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticker: str
    company_name: str
    sentiment: Sentiment
    confidence: int
    information_type: InformationType
    evidence_quality: EvidenceQuality
    time_horizon: TimeHorizon
    claim: str
    evidence_in_post: str | None
    potential_impact: str | None
    reasoning: str | None
    caveat: str | None
    created_at: datetime


class PostSourceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    display_name: str | None


class PostRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_id: int
    x_post_id: str
    text: str
    post_url: str | None
    published_at: datetime
    collected_at: datetime
    created_at: datetime
    source: PostSourceRead
    analyses: list[PostAnalysisRead] = Field(default_factory=list)


class PostListItem(BaseModel):
    id: int
    source: str
    x_post_id: str
    text: str
    post_url: str | None
    ticker: str | None
    sentiment: Sentiment | None
    confidence: int | None
    published_at: datetime


class PostListResponse(BaseModel):
    items: list[PostListItem]
    total: int
