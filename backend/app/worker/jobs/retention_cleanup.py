"""Purge data older than the retention window."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.logging_config import get_logger
from app.services.history_service import HistoryService

logger = get_logger(__name__)


async def run_retention_cleanup(session: AsyncSession) -> None:
    settings = get_settings()
    service = HistoryService(session, settings=settings)
    counts = await service.purge_old_data()
    logger.info("Retention cleanup: %s", counts)
