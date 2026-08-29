"""Signal aggregation logic and API tests."""

from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import EvidenceQuality, Sentiment
from app.services.signal_service import aggregate_analyses, weighted_contribution
from tests.factories import build_analysis, build_post, build_source


def test_weighted_contribution_uses_direction_confidence_and_evidence() -> None:
    source = build_source()
    post = build_post(source)
    analysis = build_analysis(
        post,
        sentiment=Sentiment.BULLISH,
        confidence=80,
        evidence_quality=EvidenceQuality.MEDIUM,
    )

    assert weighted_contribution(analysis) == pytest.approx(0.6)


def test_aggregate_analyses_returns_bullish_signal_for_positive_average() -> None:
    source = build_source()
    post = build_post(source)
    analyses = [
        build_analysis(post, ticker="NVDA", sentiment=Sentiment.BULLISH, confidence=90),
        build_analysis(
            post,
            ticker="NVDA",
            sentiment=Sentiment.BULLISH,
            confidence=70,
            evidence_quality=EvidenceQuality.LOW,
        ),
        build_analysis(post, ticker="NVDA", sentiment=Sentiment.NEUTRAL, confidence=50),
        build_analysis(post, ticker="NVDA", sentiment=Sentiment.BEARISH, confidence=60),
    ]

    signal = aggregate_analyses(analyses, ticker="nvda")

    assert signal.ticker == "NVDA"
    assert signal.company_name == "NVIDIA"
    assert signal.sentiment is Sentiment.BULLISH
    assert signal.mentions == 4
    assert signal.bullish_mentions == 2
    assert signal.neutral_mentions == 1
    assert signal.bearish_mentions == 1
    assert 0 <= signal.signal_strength <= 100


def test_aggregate_analyses_returns_bearish_signal_for_negative_average() -> None:
    source = build_source()
    post = build_post(source)
    analyses = [
        build_analysis(post, ticker="TSLA", company_name="Tesla", sentiment=Sentiment.BEARISH, confidence=90),
        build_analysis(
            post,
            ticker="TSLA",
            company_name="Tesla",
            sentiment=Sentiment.BEARISH,
            confidence=80,
            evidence_quality=EvidenceQuality.HIGH,
        ),
        build_analysis(
            post,
            ticker="TSLA",
            company_name="Tesla",
            sentiment=Sentiment.BULLISH,
            confidence=40,
        ),
    ]

    signal = aggregate_analyses(analyses, ticker="TSLA")

    assert signal.sentiment is Sentiment.BEARISH
    assert signal.bearish_mentions == 2
    assert signal.bullish_mentions == 1


def test_aggregate_analyses_treats_unclear_as_neutral_for_counts() -> None:
    source = build_source()
    post = build_post(source)
    analyses = [
        build_analysis(post, ticker="AMD", company_name="AMD", sentiment=Sentiment.UNCLEAR, confidence=30),
    ]

    signal = aggregate_analyses(analyses, ticker="AMD")

    assert signal.neutral_mentions == 1
    assert signal.sentiment is Sentiment.NEUTRAL
    assert signal.signal_strength == 0


async def test_list_signals_returns_aggregated_tickers(
    client: AsyncClient,
    session: AsyncSession,
) -> None:
    source = build_source()
    recent = datetime.now(tz=UTC) - timedelta(hours=2)
    stale = datetime.now(tz=UTC) - timedelta(hours=48)

    nvda_post = build_post(source, x_post_id="nvda-1", published_at=recent)
    tsla_post = build_post(source, x_post_id="tsla-1", published_at=recent)
    stale_post = build_post(source, x_post_id="stale-1", published_at=stale)

    session.add_all(
        [
            source,
            nvda_post,
            tsla_post,
            stale_post,
            build_analysis(nvda_post, ticker="NVDA", sentiment=Sentiment.BULLISH, confidence=90),
            build_analysis(nvda_post, ticker="NVDA", sentiment=Sentiment.BULLISH, confidence=80),
            build_analysis(tsla_post, ticker="TSLA", company_name="Tesla", sentiment=Sentiment.BEARISH, confidence=85),
            build_analysis(stale_post, ticker="INTC", company_name="Intel", sentiment=Sentiment.BULLISH, confidence=95),
        ]
    )
    await session.commit()

    response = await client.get("/api/signals?hours=24&limit=10")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 2
    tickers = {item["ticker"] for item in payload}
    assert tickers == {"NVDA", "TSLA"}
    nvda = next(item for item in payload if item["ticker"] == "NVDA")
    assert nvda["mentions"] == 2
    assert nvda["bullish_mentions"] == 2
    assert nvda["sentiment"] == "bullish"


async def test_get_stock_detail_returns_analyses_with_post_context(
    client: AsyncClient,
    session: AsyncSession,
) -> None:
    source = build_source(username="market_watch")
    post = build_post(
        source,
        x_post_id="detail-1",
        text="GPU demand keeps rising.",
        published_at=datetime.now(tz=UTC) - timedelta(hours=1),
    )
    analysis = build_analysis(post, ticker="NVDA", sentiment=Sentiment.BULLISH, confidence=82)
    session.add_all([source, post, analysis])
    await session.commit()

    response = await client.get("/api/stocks/NVDA?hours=24")

    assert response.status_code == 200
    payload = response.json()
    assert payload["ticker"] == "NVDA"
    assert payload["mentions"] == 1
    assert payload["signal_strength"] >= 0
    assert len(payload["analyses"]) == 1
    item = payload["analyses"][0]
    assert item["source"] == "market_watch"
    assert item["post_text"] == "GPU demand keeps rising."
    assert item["sentiment"] == "bullish"
    assert item["confidence"] == 82


async def test_get_stock_detail_returns_404_for_unknown_ticker(client: AsyncClient) -> None:
    response = await client.get("/api/stocks/UNKNOWN?hours=24")

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "ticker_not_found"
