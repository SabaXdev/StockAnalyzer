"""Normalized feed item API schemas."""

from pydantic import BaseModel


class ItemScoreRead(BaseModel):
    relevance: int
    sentiment: str
    importance: int
    reasoning: str | None

    model_config = {"from_attributes": True}


class FeedItemRead(BaseModel):
    id: int
    source_type: str
    ticker: str
    title: str | None
    body: str
    url: str | None
    published_at: str
    score: ItemScoreRead | None

    @classmethod
    def from_model(cls, item: object) -> "FeedItemRead":
        score = getattr(item, "score", None)
        published = getattr(item, "published_at")
        return cls(
            id=getattr(item, "id"),
            source_type=getattr(item, "source_type").value,
            ticker=getattr(item, "ticker"),
            title=getattr(item, "title"),
            body=getattr(item, "body"),
            url=getattr(item, "url"),
            published_at=published.isoformat() if published else "",
            score=ItemScoreRead.model_validate(score) if score else None,
        )
