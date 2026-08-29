"""Schemas for the AI stages. Every LLM response is validated against these."""

import re

from pydantic import BaseModel, Field, field_validator, model_validator

from app.enums import (
    ConfidenceBound,
    EvidenceQuality,
    InformationType,
    Sentiment,
    TickerPlaceholder,
    TimeHorizon,
)

TICKER_PATTERN = re.compile(r"^[A-Z][A-Z0-9]{0,5}(?:[.\-][A-Z]{1,2})?$")
_PLACEHOLDERS = {member.value for member in TickerPlaceholder}
UNCLEAR_CONFIDENCE_CEILING = 50


def is_valid_ticker(ticker: str) -> bool:
    """Reject placeholders and malformed symbols so no invented ticker is stored."""
    candidate = ticker.strip().upper()
    return bool(candidate) and candidate not in _PLACEHOLDERS and bool(TICKER_PATTERN.match(candidate))


class ExtractedCompany(BaseModel):
    ticker: str
    company_name: str
    claim: str
    information_type: InformationType = InformationType.OTHER
    evidence_in_post: str | None = None

    @field_validator("ticker", mode="before")
    @classmethod
    def _normalize_ticker(cls, value: str) -> str:
        return str(value).strip().lstrip("$").upper()

    @field_validator("company_name", "claim", mode="before")
    @classmethod
    def _strip_text(cls, value: str) -> str:
        return str(value).strip()

    @field_validator("evidence_in_post", mode="before")
    @classmethod
    def _empty_evidence_is_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = str(value).strip()
        return stripped or None


class ExtractionResult(BaseModel):
    relevant: bool = False
    companies: list[ExtractedCompany] = Field(default_factory=list)

    @model_validator(mode="after")
    def _drop_unusable_companies(self) -> "ExtractionResult":
        usable = [
            company
            for company in self.companies
            if is_valid_ticker(company.ticker) and company.company_name and company.claim
        ]
        self.companies = usable
        self.relevant = self.relevant and bool(usable)
        return self


class ImpactAnalysisResult(BaseModel):
    """Stage 2 output: potential impact of one claim on one company."""

    sentiment: Sentiment = Sentiment.UNCLEAR
    confidence: int = ConfidenceBound.MIN.value
    evidence_quality: EvidenceQuality = EvidenceQuality.UNKNOWN
    time_horizon: TimeHorizon = TimeHorizon.UNKNOWN
    reasoning: str | None = None
    caveat: str | None = None

    @field_validator("confidence", mode="before")
    @classmethod
    def _clamp_confidence(cls, value: int) -> int:
        """Out-of-range scores are clamped so one sloppy number cannot fail a run."""
        confidence = int(value)
        return max(ConfidenceBound.MIN.value, min(ConfidenceBound.MAX.value, confidence))

    @field_validator("reasoning", "caveat", mode="before")
    @classmethod
    def _empty_text_is_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = str(value).strip()
        return stripped or None

    @model_validator(mode="after")
    def _unclear_impact_cannot_be_confident(self) -> "ImpactAnalysisResult":
        """An unclear direction must not carry a high confidence score."""
        if self.sentiment is Sentiment.UNCLEAR:
            self.confidence = min(self.confidence, UNCLEAR_CONFIDENCE_CEILING)
        return self
