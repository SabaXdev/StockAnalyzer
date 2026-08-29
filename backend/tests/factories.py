"""Object builders keeping tests focused on the behaviour under test."""

from datetime import UTC, datetime

from app.enums import EvidenceQuality, InformationType, Sentiment, TimeHorizon
from app.models import Post, Source, StockAnalysis


def build_source(username: str = "demo_account", **overrides: object) -> Source:
    defaults: dict[str, object] = {
        "username": username,
        "display_name": "Demo Account",
        "x_user_id": f"x-{username}",
        "active": True,
    }
    return Source(**{**defaults, **overrides})


def build_post(source: Source, x_post_id: str = "mock-1", **overrides: object) -> Post:
    defaults: dict[str, object] = {
        "source": source,
        "x_post_id": x_post_id,
        "text": "AI infrastructure spending continues to accelerate.",
        "post_url": f"https://x.com/{source.username}/status/{x_post_id}",
        "published_at": datetime(2026, 8, 1, 12, 0, tzinfo=UTC),
    }
    return Post(**{**defaults, **overrides})


def build_analysis(post: Post, ticker: str = "NVDA", **overrides: object) -> StockAnalysis:
    defaults: dict[str, object] = {
        "post": post,
        "ticker": ticker,
        "company_name": "NVIDIA",
        "relevant": True,
        "sentiment": Sentiment.BULLISH,
        "confidence": 82,
        "information_type": InformationType.PREDICTION,
        "evidence_quality": EvidenceQuality.MEDIUM,
        "time_horizon": TimeHorizon.MEDIUM_TERM,
        "claim": "AI infrastructure spending is expected to increase.",
        "evidence_in_post": "The author references increasing AI infrastructure spending.",
        "reasoning": "Higher AI infrastructure spending could increase demand for GPUs.",
        "caveat": "The post contains no primary-source evidence.",
    }
    return StockAnalysis(**{**defaults, **overrides})
