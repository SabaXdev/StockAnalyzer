"""Watchlist API schemas."""

from pydantic import BaseModel, Field


class WatchlistItemCreate(BaseModel):
    ticker: str = Field(min_length=1, max_length=16)
    company_name: str | None = None
    alert_threshold_pct: float = Field(default=3.0, ge=0.1, le=50.0)
    alert_volume_multiplier: float = Field(default=3.0, ge=1.0, le=20.0)
    gap_threshold_pct: float = Field(default=2.0, ge=0.1, le=50.0)
    enabled_sources: list[str] = Field(default_factory=lambda: ["x", "news", "sec", "market", "ratings"])
    active: bool = True


class WatchlistItemUpdate(BaseModel):
    company_name: str | None = None
    alert_threshold_pct: float | None = Field(default=None, ge=0.1, le=50.0)
    alert_volume_multiplier: float | None = Field(default=None, ge=1.0, le=20.0)
    gap_threshold_pct: float | None = Field(default=None, ge=0.1, le=50.0)
    enabled_sources: list[str] | None = None
    active: bool | None = None


class WatchlistItemRead(BaseModel):
    id: int
    ticker: str
    company_name: str | None
    alert_threshold_pct: float
    alert_volume_multiplier: float
    gap_threshold_pct: float
    enabled_sources: list[str]
    active: bool

    model_config = {"from_attributes": True}

    @classmethod
    def from_model(cls, item: object) -> "WatchlistItemRead":
        enabled = getattr(item, "enabled_sources", "")
        return cls(
            id=getattr(item, "id"),
            ticker=getattr(item, "ticker"),
            company_name=getattr(item, "company_name"),
            alert_threshold_pct=getattr(item, "alert_threshold_pct"),
            alert_volume_multiplier=getattr(item, "alert_volume_multiplier"),
            gap_threshold_pct=getattr(item, "gap_threshold_pct"),
            enabled_sources=[part for part in enabled.split(",") if part],
            active=getattr(item, "active"),
        )
