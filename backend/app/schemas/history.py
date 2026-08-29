"""History API response schemas."""

from pydantic import BaseModel


class HistoryPoint(BaseModel):
    date: str
    sentiment_score: float
    mention_count: int
    avg_importance: float
    avg_daily_mentions: float | None = None


class SentimentHistoryResponse(BaseModel):
    ticker: str
    days: int
    points: list[HistoryPoint]


class ThesisHistoryItem(BaseModel):
    digest_date: str
    summary: str
    thesis: str
    thesis_delta: str | None


class DigestRunRead(BaseModel):
    id: int
    started_at: str
    completed_at: str | None
    status: str
    items_collected: int
    syntheses_created: int
    errors: str | None

    model_config = {"from_attributes": True}

    @classmethod
    def from_model(cls, run: object) -> "DigestRunRead":
        started = getattr(run, "started_at")
        completed = getattr(run, "completed_at")
        return cls(
            id=getattr(run, "id"),
            started_at=started.isoformat() if started else "",
            completed_at=completed.isoformat() if completed else None,
            status=getattr(run, "status").value,
            items_collected=getattr(run, "items_collected"),
            syntheses_created=getattr(run, "syntheses_created"),
            errors=getattr(run, "errors"),
        )


class StockSynthesisRead(BaseModel):
    ticker: str
    digest_date: str
    summary: str
    short_view: str
    long_view: str
    thesis: str
    thesis_delta: str | None

    model_config = {"from_attributes": True}

    @classmethod
    def from_model(cls, synthesis: object) -> "StockSynthesisRead":
        digest_date = getattr(synthesis, "digest_date")
        return cls(
            ticker=getattr(synthesis, "ticker"),
            digest_date=str(digest_date),
            summary=getattr(synthesis, "summary"),
            short_view=getattr(synthesis, "short_view"),
            long_view=getattr(synthesis, "long_view"),
            thesis=getattr(synthesis, "thesis"),
            thesis_delta=getattr(synthesis, "thesis_delta"),
        )


class AnomalyEventRead(BaseModel):
    id: int
    ticker: str
    trigger_type: str
    severity: int
    price_change_pct: float | None
    volume_ratio: float | None
    explanation: str
    sources: str | None
    detected_at: str

    model_config = {"from_attributes": True}

    @classmethod
    def from_model(cls, event: object) -> "AnomalyEventRead":
        detected = getattr(event, "detected_at")
        return cls(
            id=getattr(event, "id"),
            ticker=getattr(event, "ticker"),
            trigger_type=getattr(event, "trigger_type").value,
            severity=getattr(event, "severity"),
            price_change_pct=getattr(event, "price_change_pct"),
            volume_ratio=getattr(event, "volume_ratio"),
            explanation=getattr(event, "explanation"),
            sources=getattr(event, "sources"),
            detected_at=detected.isoformat() if detected else "",
        )
