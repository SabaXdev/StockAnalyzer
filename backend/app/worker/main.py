"""Background scheduler for daily digest, anomaly watcher, and retention."""

from __future__ import annotations

import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import get_settings
from app.database import create_engine
from app.logging_config import configure_logging, get_logger
from app.worker.jobs.anomaly_watcher import run_anomaly_watcher
from app.worker.jobs.daily_digest import run_daily_digest
from app.worker.jobs.retention_cleanup import run_retention_cleanup

logger = get_logger(__name__)


async def async_main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    logging.getLogger("apscheduler").setLevel(logging.WARNING)

    if not settings.worker_enabled:
        logger.info("Worker disabled (WORKER_ENABLED=false); exiting")
        return

    engine = create_engine(settings)
    session_factory = async_sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)

    async def daily_digest_job() -> None:
        async with session_factory() as session:
            await run_daily_digest(session)

    async def anomaly_watcher_job() -> None:
        async with session_factory() as session:
            await run_anomaly_watcher(session)

    async def retention_cleanup_job() -> None:
        async with session_factory() as session:
            await run_retention_cleanup(session)

    scheduler = AsyncIOScheduler(timezone=settings.digest_timezone)

    scheduler.add_job(
        daily_digest_job,
        trigger="cron",
        hour=settings.digest_cron_hour,
        minute=settings.digest_cron_minute,
        id="daily_digest",
        replace_existing=True,
    )
    if settings.anomaly_enabled:
        scheduler.add_job(
            anomaly_watcher_job,
            trigger="interval",
            seconds=settings.anomaly_poll_interval_seconds,
            id="anomaly_watcher",
            replace_existing=True,
        )
    scheduler.add_job(
        retention_cleanup_job,
        trigger="cron",
        hour=2,
        minute=0,
        id="retention_cleanup",
        replace_existing=True,
    )

    scheduler.start()
    logger.info(
        "Worker started (digest %02d:%02d %s, anomaly every %ss)",
        settings.digest_cron_hour,
        settings.digest_cron_minute,
        settings.digest_timezone,
        settings.anomaly_poll_interval_seconds,
    )

    try:
        while True:
            await asyncio.sleep(3600)
    finally:
        scheduler.shutdown()
        await engine.dispose()


def main() -> None:
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
