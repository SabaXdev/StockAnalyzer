"""Loop 2 market-hours anomaly watcher job."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.logging_config import get_logger
from app.services.anomaly_service import AnomalyService
from app.services.market_hours import is_market_open

logger = get_logger(__name__)


async def run_anomaly_watcher(session: AsyncSession) -> None:
    settings = get_settings()
    if not settings.anomaly_enabled:
        return

    if not is_market_open():
        return

    service = AnomalyService(session, settings=settings)
    events = await service.run_check()
    if events:
        logger.info("Anomaly watcher detected %s events", len(events))
