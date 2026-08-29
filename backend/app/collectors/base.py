"""Normalized item shape returned by all collectors."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from app.enums import SourceType


@dataclass(frozen=True)
class CollectorItem:
    source_type: SourceType
    external_id: str
    ticker: str
    title: str | None
    body: str
    url: str | None
    published_at: datetime
    raw_payload: dict[str, Any] = field(default_factory=dict)
    post_id: int | None = None


@dataclass
class CollectorResult:
    items: list[CollectorItem] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
