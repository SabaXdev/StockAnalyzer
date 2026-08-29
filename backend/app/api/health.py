"""Liveness and readiness endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.tags import ApiTag
from app.database import get_session
from app.logging_config import get_logger
from app.schemas.health import HealthResponse, HealthStatus

logger = get_logger(__name__)

router = APIRouter(tags=[ApiTag.HEALTH])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("/health", response_model=HealthResponse, summary="Liveness probe")
async def health() -> HealthResponse:
    return HealthResponse(status=HealthStatus.OK)


@router.get("/health/ready", response_model=HealthResponse, summary="Readiness probe")
async def readiness(session: SessionDep) -> HealthResponse:
    """Reports degraded instead of failing so the probe stays informative."""
    try:
        await session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.exception("Database readiness check failed")
        return HealthResponse(status=HealthStatus.DEGRADED)
    return HealthResponse(status=HealthStatus.OK)
