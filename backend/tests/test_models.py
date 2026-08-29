import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import Sentiment
from app.models import Post, Source, StockAnalysis
from tests.factories import build_analysis, build_post, build_source


async def test_source_is_active_by_default(session: AsyncSession) -> None:
    source = Source(username="demo_account")

    session.add(source)
    await session.commit()

    assert source.id is not None
    assert source.active is True


async def test_duplicate_username_is_rejected(session: AsyncSession) -> None:
    session.add(build_source(username="demo_account"))
    await session.commit()

    session.add(build_source(username="demo_account", x_user_id="x-other"))

    with pytest.raises(IntegrityError):
        await session.commit()


async def test_duplicate_x_post_id_is_rejected(session: AsyncSession) -> None:
    source = build_source()
    session.add(build_post(source, x_post_id="mock-1"))
    await session.commit()

    session.add(build_post(source, x_post_id="mock-1"))

    with pytest.raises(IntegrityError):
        await session.commit()


async def test_post_keeps_original_text(session: AsyncSession) -> None:
    original = "NVIDIA looks well positioned to benefit from AI capex."
    source = build_source()
    post = build_post(source, text=original)
    session.add(build_analysis(post, claim="A rewritten AI claim."))
    await session.commit()

    stored = await session.scalar(select(Post).where(Post.id == post.id))

    assert stored is not None
    assert stored.text == original


async def test_one_post_can_reference_multiple_companies(session: AsyncSession) -> None:
    source = build_source()
    post = build_post(source)
    session.add_all(
        [
            build_analysis(post, ticker="NVDA", company_name="NVIDIA"),
            build_analysis(post, ticker="AMD", company_name="AMD", sentiment=Sentiment.BEARISH),
        ]
    )
    await session.commit()

    analyses = (await session.scalars(select(StockAnalysis).where(StockAnalysis.post_id == post.id))).all()

    assert {analysis.ticker for analysis in analyses} == {"NVDA", "AMD"}


async def test_sentiment_is_persisted_as_enum(session: AsyncSession) -> None:
    post = build_post(build_source())
    analysis = build_analysis(post, sentiment=Sentiment.BEARISH)
    session.add(analysis)
    await session.commit()
    session.expunge_all()

    stored = await session.scalar(select(StockAnalysis).where(StockAnalysis.id == analysis.id))

    assert stored is not None
    assert stored.sentiment is Sentiment.BEARISH


@pytest.mark.parametrize("confidence", [-1, 101])
async def test_confidence_outside_bounds_is_rejected(session: AsyncSession, confidence: int) -> None:
    post = build_post(build_source())
    session.add(build_analysis(post, confidence=confidence))

    with pytest.raises(IntegrityError):
        await session.commit()


async def test_invalid_sentiment_value_is_rejected(session: AsyncSession) -> None:
    post = build_post(build_source())
    session.add(build_analysis(post, sentiment="very_bullish"))

    with pytest.raises(StatementError):
        await session.commit()
