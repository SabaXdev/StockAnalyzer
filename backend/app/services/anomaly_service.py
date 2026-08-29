"""Loop 2 anomaly detection, explanation, and Telegram alerting."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.collectors.market_collector import MarketCollector
from app.config import Settings, get_settings
from app.enums import AnomalyTriggerType, SourceType
from app.logging_config import get_logger
from app.models import AnomalyEvent, Item, PriceSnapshot, WatchlistItem
from app.prompts.anomaly_prompt import (
    ANOMALY_JSON_SCHEMA,
    ANOMALY_SYSTEM_PROMPT,
    build_anomaly_user_prompt,
)
from app.services.ai_service import AIServiceError, create_ai_service
from app.services.anomaly_rules import (
    AnomalyHit,
    QuoteSnapshot,
    WatchlistThresholds,
    build_quote,
    evaluate_rules,
    merge_watchlist_thresholds,
)
from app.services.common import normalize_ticker
from app.services.market_hours import is_market_open
from app.services.notification_service import NotificationService
from app.services.on_demand_fetch_service import OnDemandFetchService
from app.services.synthesis_service import SynthesisService
from app.services.user_settings_service import UserSettingsService

logger = get_logger(__name__)


class AnomalyService:
    def __init__(self, session: AsyncSession, *, settings: Settings | None = None) -> None:
        self._session = session
        self._settings = settings or get_settings()

    async def run_check(self, *, force: bool = False) -> list[AnomalyEvent]:
        if not force and not is_market_open():
            logger.debug("Market closed; skipping anomaly check")
            return []

        watchlist_items = list(
            await self._session.scalars(select(WatchlistItem).where(WatchlistItem.active.is_(True)))
        )
        if not watchlist_items:
            return []

        thresholds_map = merge_watchlist_thresholds(watchlist_items)
        market = MarketCollector(session=self._session, settings=self._settings)
        events: list[AnomalyEvent] = []

        try:
            for ticker, thresholds in thresholds_map.items():
                event = await self._check_ticker(thresholds, market)
                if event is not None:
                    events.append(event)
        finally:
            await market.aclose()

        if events:
            await self._notify_subscribers(events)
        return events

    async def _check_ticker(
        self,
        thresholds: WatchlistThresholds,
        market: MarketCollector,
    ) -> AnomalyEvent | None:
        ticker = normalize_ticker(thresholds.ticker)
        raw_quote = await market.fetch_current_quote(ticker)
        if raw_quote is None:
            return None

        quote = build_quote(raw_quote)
        if quote is None:
            return None

        prior = await self._session.scalar(
            select(PriceSnapshot)
            .where(PriceSnapshot.ticker == ticker)
            .order_by(PriceSnapshot.snapshot_at.desc())
            .limit(1)
        )

        has_filing = await self._has_recent_filing(ticker)
        hit = evaluate_rules(thresholds, quote, prior, has_recent_filing=has_filing)

        await self._save_snapshot(ticker, quote, raw_quote)

        if hit is None:
            return None

        if await self._is_on_cooldown(ticker, hit.trigger_type):
            return None

        explanation, severity, sources = await self._explain_anomaly(ticker=ticker, hit=hit)
        severity = max(severity, hit.severity_hint)

        event = AnomalyEvent(
            ticker=ticker,
            trigger_type=hit.trigger_type,
            severity=severity,
            price_change_pct=hit.price_change_pct,
            volume_ratio=hit.volume_ratio,
            explanation=explanation,
            sources=sources,
            detected_at=datetime.now(tz=UTC),
        )
        self._session.add(event)
        await self._session.commit()
        await self._session.refresh(event)
        logger.info("Anomaly detected: %s %s severity=%s", ticker, hit.trigger_type.value, severity)
        return event

    async def _save_snapshot(self, ticker: str, quote: QuoteSnapshot, raw: dict) -> None:
        now = datetime.now(tz=UTC)
        self._session.add(
            PriceSnapshot(
                ticker=ticker,
                snapshot_at=now,
                open=quote.open,
                high=raw.get("h"),
                low=raw.get("l"),
                close=quote.close,
                volume=quote.volume,
            )
        )
        await self._session.commit()

    async def _has_recent_filing(self, ticker: str) -> bool:
        cutoff = datetime.now(tz=UTC) - timedelta(minutes=30)
        count = await self._session.scalar(
            select(func.count(Item.id)).where(
                Item.ticker == ticker,
                Item.source_type == SourceType.SEC,
                Item.published_at >= cutoff,
            )
        )
        return bool(count and count > 0)

    async def _is_on_cooldown(self, ticker: str, trigger: AnomalyTriggerType) -> bool:
        cooldown = timedelta(minutes=self._settings.anomaly_cooldown_minutes)
        recent = await self._session.scalar(
            select(AnomalyEvent).where(
                AnomalyEvent.ticker == ticker,
                AnomalyEvent.trigger_type == trigger,
                AnomalyEvent.detected_at >= datetime.now(tz=UTC) - cooldown,
            )
        )
        return recent is not None

    async def _explain_anomaly(
        self,
        *,
        ticker: str,
        hit: AnomalyHit,
    ) -> tuple[str, int, str | None]:
        context = await OnDemandFetchService(self._session, settings=self._settings).fetch_context(ticker)
        synthesis = await SynthesisService(self._session, settings=self._settings).get_latest(ticker)

        ai = create_ai_service(self._settings)
        try:
            parsed = await ai.complete_json(
                system_prompt=ANOMALY_SYSTEM_PROMPT,
                user_prompt=build_anomaly_user_prompt(
                    ticker=ticker,
                    trigger_type=hit.trigger_type.value,
                    price_change_pct=hit.price_change_pct,
                    volume_ratio=hit.volume_ratio,
                    context_items=context,
                    prior_thesis=synthesis.thesis if synthesis else None,
                ),
                schema_name="anomaly_explanation",
                json_schema=ANOMALY_JSON_SCHEMA,
            )
        except AIServiceError:
            return (
                _fallback_explanation(ticker, hit),
                hit.severity_hint,
                None,
            )
        finally:
            await ai.aclose()

        return (
            parsed["explanation"],
            int(parsed["severity"]),
            parsed.get("sources_summary"),
        )

    async def _notify_subscribers(self, events: list[AnomalyEvent]) -> None:
        settings_service = UserSettingsService(self._session)
        subscribers = await settings_service.list_anomaly_subscribers()
        if not subscribers:
            return

        user_tickers = await _watchlist_tickers_by_user(self._session)
        notifier = NotificationService(settings=self._settings)
        try:
            for user_id, user_settings in subscribers:
                tickers = user_tickers.get(user_id, set())
                for event in events:
                    if event.ticker in tickers and user_settings.telegram_chat_id:
                        sent = await notifier.send_anomaly_alert(
                            user_settings.telegram_chat_id,
                            event,
                        )
                        if sent and event.notified_at is None:
                            event.notified_at = datetime.now(tz=UTC)
            await self._session.commit()
        finally:
            await notifier.aclose()

    async def list_recent_for_user(self, user_id: int, *, limit: int = 50) -> list[AnomalyEvent]:
        tickers = set(
            await self._session.scalars(
                select(WatchlistItem.ticker).where(
                    WatchlistItem.user_id == user_id,
                    WatchlistItem.active.is_(True),
                )
            )
        )
        if not tickers:
            return []

        normalized = {normalize_ticker(t) for t in tickers}
        events = await self._session.scalars(
            select(AnomalyEvent)
            .where(AnomalyEvent.ticker.in_(normalized))
            .order_by(AnomalyEvent.detected_at.desc())
            .limit(limit)
        )
        return list(events)


async def _watchlist_tickers_by_user(session: AsyncSession) -> dict[int, set[str]]:
    rows = list(await session.scalars(select(WatchlistItem).where(WatchlistItem.active.is_(True))))
    mapping: dict[int, set[str]] = {}
    for row in rows:
        mapping.setdefault(row.user_id, set()).add(normalize_ticker(row.ticker))
    return mapping


def _fallback_explanation(ticker: str, hit: AnomalyHit) -> str:
    parts = [f"{ticker}: {hit.trigger_type.value.replace('_', ' ')}"]
    if hit.price_change_pct is not None:
        parts.append(f"price change {hit.price_change_pct:+.2f}%")
    if hit.volume_ratio is not None:
        parts.append(f"volume {hit.volume_ratio:.1f}x baseline")
    if hit.gap_pct is not None:
        parts.append(f"gap {hit.gap_pct:+.2f}%")
    return ". ".join(parts) + "."