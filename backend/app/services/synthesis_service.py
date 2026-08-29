"""AI Layer 2: per-stock daily synthesis."""

from datetime import UTC, date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.config import Settings, get_settings
from app.logging_config import get_logger
from app.models import Item, StockSynthesis
from app.prompts.synthesis_prompt import (
    SYNTHESIS_JSON_SCHEMA,
    SYNTHESIS_SYSTEM_PROMPT,
    build_synthesis_user_prompt,
)
from app.services.ai_service import AIService, AIServiceError, create_ai_service
from app.services.common import normalize_ticker
from app.services.signal_service import SignalService

logger = get_logger(__name__)


class SynthesisService:
    def __init__(
        self,
        session: AsyncSession,
        *,
        settings: Settings | None = None,
        ai_service: AIService | None = None,
    ) -> None:
        self._session = session
        self._settings = settings or get_settings()
        self._ai_service = ai_service

    async def get_latest(self, ticker: str) -> StockSynthesis | None:
        normalized = normalize_ticker(ticker)
        return await self._session.scalar(
            select(StockSynthesis)
            .where(StockSynthesis.ticker == normalized)
            .order_by(StockSynthesis.digest_date.desc())
            .limit(1)
        )

    async def get_for_date(self, ticker: str, digest_date: date) -> StockSynthesis | None:
        normalized = normalize_ticker(ticker)
        return await self._session.scalar(
            select(StockSynthesis).where(
                StockSynthesis.ticker == normalized,
                StockSynthesis.digest_date == digest_date,
            )
        )

    async def synthesize_ticker(self, ticker: str, *, digest_date: date | None = None) -> StockSynthesis | None:
        normalized = normalize_ticker(ticker)
        target_date = digest_date or datetime.now(tz=UTC).date()

        existing = await self.get_for_date(normalized, target_date)
        if existing is not None:
            return existing

        signal_service = SignalService(self._session)
        stock_detail = await signal_service.get_stock_detail(normalized, hours=24)
        signal_summary = "No recent analyses."
        if stock_detail is not None:
            signal_summary = (
                f"Sentiment: {stock_detail.sentiment.value}, "
                f"strength: {stock_detail.signal_strength}, mentions: {stock_detail.mentions}"
            )

        cutoff = datetime.now(tz=UTC) - timedelta(hours=24)
        items = list(
            await self._session.scalars(
                select(Item)
                .options(joinedload(Item.score))
                .where(Item.ticker == normalized, Item.published_at >= cutoff)
                .order_by(Item.published_at.desc())
                .limit(20)
            )
        )
        items_text = self._format_items(items)

        prior = await self.get_for_date(normalized, target_date - timedelta(days=1))
        prior_thesis = prior.thesis if prior else None

        ai_service = self._ai_service or create_ai_service(self._settings)
        owned = self._ai_service is None
        try:
            parsed = await ai_service.complete_json(
                system_prompt=SYNTHESIS_SYSTEM_PROMPT,
                user_prompt=build_synthesis_user_prompt(
                    ticker=normalized,
                    items_text=items_text,
                    signal_summary=signal_summary,
                    prior_thesis=prior_thesis,
                ),
                schema_name="stock_synthesis",
                json_schema=SYNTHESIS_JSON_SCHEMA,
            )
        except AIServiceError as exc:
            logger.error("Synthesis failed for %s: %s", normalized, exc.message)
            return None
        finally:
            if owned:
                await ai_service.aclose()

        synthesis = StockSynthesis(
            ticker=normalized,
            digest_date=target_date,
            summary=parsed["summary"],
            short_view=parsed["short_view"],
            long_view=parsed["long_view"],
            thesis=parsed["thesis"],
            thesis_delta=parsed.get("thesis_delta"),
        )
        self._session.add(synthesis)
        await self._session.commit()
        await self._session.refresh(synthesis)
        return synthesis

    async def synthesize_tickers(self, tickers: list[str]) -> list[StockSynthesis]:
        results: list[StockSynthesis] = []
        for ticker in tickers:
            synthesis = await self.synthesize_ticker(ticker)
            if synthesis is not None:
                results.append(synthesis)
        return results

    @staticmethod
    def _format_items(items: list[Item]) -> str:
        def sort_key(item: Item) -> tuple[int, float]:
            if item.score is not None:
                return (item.score.importance, item.published_at.timestamp())
            return (0, item.published_at.timestamp())

        lines: list[str] = []
        for item in sorted(items, key=sort_key, reverse=True):
            score = item.score
            score_text = ""
            if score is not None:
                score_text = (
                    f" [rel={score.relevance}, imp={score.importance}, "
                    f"sent={score.sentiment.value}]"
                )
            title = item.title or item.body[:120]
            lines.append(f"- ({item.source_type.value}) {title}{score_text}")
        return "\n".join(lines)
