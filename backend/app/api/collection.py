"""Collection endpoints."""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CollectionServiceDep
from app.api.tags import ApiTag
from app.schemas.collection import CollectionRunSummary
from app.schemas.errors import ErrorResponse
from app.services.ai_service import AIConfigurationError, AICredentialsError, AIServiceError
from app.services.x_service import XConfigurationError, XCredentialsError, XServiceError

router = APIRouter(prefix="/collection", tags=[ApiTag.COLLECTION])

_UPSTREAM_ERROR_STATUS: tuple[tuple[type[Exception], int], ...] = (
    ((XCredentialsError, AICredentialsError), status.HTTP_401_UNAUTHORIZED),
    ((XConfigurationError, AIConfigurationError), status.HTTP_400_BAD_REQUEST),
)


def _status_for(error: XServiceError | AIServiceError) -> int:
    for error_types, http_status in _UPSTREAM_ERROR_STATUS:
        if isinstance(error, error_types):
            return http_status
    return status.HTTP_503_SERVICE_UNAVAILABLE


@router.post(
    "/run",
    response_model=CollectionRunSummary,
    summary="Collect recent posts from active X sources and analyze them",
    responses={
        status.HTTP_400_BAD_REQUEST: {"model": ErrorResponse},
        status.HTTP_401_UNAUTHORIZED: {"model": ErrorResponse},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"model": ErrorResponse},
    },
)
async def run_collection(service: CollectionServiceDep) -> CollectionRunSummary:
    """Fetch posts from X, deduplicate, store them, and run both AI stages.

    Extraction identifies companies and claims; impact analysis then runs once per
    extracted company. A single failed post or company never aborts the run, and
    `failed` counts every such skipped item.
    """
    try:
        return await service.run()
    except (XServiceError, AIServiceError) as exc:
        raise HTTPException(
            status_code=_status_for(exc),
            detail={"detail": exc.message, "code": exc.code.value},
        ) from exc
