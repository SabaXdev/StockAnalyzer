"""Loop 1 pre-market daily digest job."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.logging_config import get_logger
from app.services.digest_service import DigestService

logger = get_logger(__name__)


async def run_daily_digest(session: AsyncSession) -> None:
    settings = get_settings()
    service = DigestService(session, settings=settings)
    run = await service.run_daily_digest()
    logger.info(
        "Daily digest finished: status=%s items=%s syntheses=%s",
        run.status.value,
        run.items_collected,
        run.syntheses_created,
    )
