"""On-demand X + news fetch when an anomaly fires."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.collectors.news_collector import NewsCollector
from app.config import Settings, get_settings
from app.enums import SourceType
from app.logging_config import get_logger
from app.services.common import normalize_ticker
from app.services.ingestion_service import IngestionService

logger = get_logger(__name__)


class OnDemandFetchService:
    def __init__(self, session: AsyncSession, *, settings: Settings | None = None) -> None:
        self._session = session
        self._settings = settings or get_settings()

    async def fetch_context(self, ticker: str) -> str:
        normalized = normalize_ticker(ticker)
        lines: list[str] = []

        news = await NewsCollector(settings=self._settings).collect([normalized])
        if news.items:
            ingested = await IngestionService(self._session).ingest(news.items)
            for item in ingested:
                lines.append(f"- (news) {item.title or item.body[:120]}")

        recent_x = await IngestionService(self._session).list_recent_for_ticker(
            normalized,
            hours=6,
            source_type=SourceType.X,
        )
        for item in recent_x[:10]:
            lines.append(f"- (x) {item.title or item.body[:120]}")

        if news.errors:
            logger.debug("On-demand news errors for %s: %s", normalized, news.errors)

        return "\n".join(lines)
