"""Orchestrates Loop 1 daily digest: multi-source collect → ingest → score → synthesize."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.enums import DigestRunStatus, SourceType
from app.logging_config import get_logger
from app.models import DigestRun, StockSynthesis, WatchlistItem
from app.services.collector_orchestrator import CollectorOrchestrator
from app.services.ingestion_service import IngestionService
from app.services.mention_baseline_service import MentionBaselineService
from app.services.notification_service import NotificationService
from app.services.scoring_service import ScoringService
from app.services.synthesis_service import SynthesisService
from app.services.user_settings_service import UserSettingsService
from app.services.watchlist_service import WatchlistService

logger = get_logger(__name__)


class DigestService:
    def __init__(self, session: AsyncSession, *, settings: Settings | None = None) -> None:
        self._session = session
        self._settings = settings or get_settings()

    async def get_latest_run(self) -> DigestRun | None:
        return await self._session.scalar(
            select(DigestRun).order_by(DigestRun.started_at.desc()).limit(1)
        )

    async def list_recent_runs(self, *, limit: int = 20) -> list[DigestRun]:
        return list(
            await self._session.scalars(
                select(DigestRun).order_by(DigestRun.started_at.desc()).limit(limit)
            )
        )

    async def run_daily_digest(self) -> DigestRun:
        run = DigestRun(
            started_at=datetime.now(tz=UTC),
            status=DigestRunStatus.RUNNING,
        )
        self._session.add(run)
        await self._session.commit()
        await self._session.refresh(run)

        errors: list[str] = []
        items_collected = 0
        syntheses_created = 0
        tickers: list[str] = []

        try:
            watchlist = WatchlistService(self._session)
            tickers = await watchlist.list_active_tickers()
            enabled_by_ticker = await self._enabled_sources_by_ticker()

            if tickers:
                orchestrator = CollectorOrchestrator(self._session, settings=self._settings)
                collector_result = await orchestrator.collect(
                    tickers,
                    enabled_by_ticker=enabled_by_ticker,
                )
                errors.extend(collector_result.errors)

                ingested = await IngestionService(self._session).ingest(collector_result.items)
                items_collected = len(ingested)

                scored = await ScoringService(self._session, settings=self._settings).score_items(ingested)
                logger.info("Scored %s new items", scored)
            else:
                logger.info("No watchlist tickers; skipping collection")

            synthesis_service = SynthesisService(self._session, settings=self._settings)
            syntheses = await synthesis_service.synthesize_tickers(tickers)
            syntheses_created = len(syntheses)

            if tickers:
                await MentionBaselineService(self._session).update_baselines(tickers)

            await self._send_digests(syntheses)
            run.status = DigestRunStatus.COMPLETED
        except Exception as exc:
            logger.exception("Daily digest failed")
            errors.append(str(exc))
            run.status = DigestRunStatus.FAILED
        finally:
            run.completed_at = datetime.now(tz=UTC)
            run.items_collected = items_collected
            run.syntheses_created = syntheses_created
            run.errors = "\n".join(errors) if errors else None
            await self._session.commit()
            await self._session.refresh(run)

        return run

    async def _enabled_sources_by_ticker(self) -> dict[str, set[SourceType]]:
        rows = list(
            await self._session.scalars(
                select(WatchlistItem).where(WatchlistItem.active.is_(True))
            )
        )
        enabled: dict[str, set[SourceType]] = {}
        for row in rows:
            sources = CollectorOrchestrator.parse_enabled_sources(row.enabled_sources)
            if not sources:
                sources = set(SourceType)
            enabled.setdefault(row.ticker, set()).update(sources)
        return enabled

    async def _send_digests(self, syntheses: list[StockSynthesis]) -> None:
        settings_service = UserSettingsService(self._session)
        subscribers = await settings_service.list_digest_subscribers()
        if not subscribers:
            return

        notifier = NotificationService(settings=self._settings)
        try:
            watchlist = WatchlistService(self._session)
            for user_id, user_settings in subscribers:
                user_tickers = set(await watchlist.list_tickers_for_user(user_id))
                user_syntheses = [s for s in syntheses if s.ticker in user_tickers]
                if user_settings.telegram_chat_id:
                    await notifier.send_digest(user_settings.telegram_chat_id, user_syntheses)
        finally:
            await notifier.aclose()
