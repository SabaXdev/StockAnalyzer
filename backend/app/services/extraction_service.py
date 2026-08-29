"""Stage 1: turn a raw post into structured company claims."""

from datetime import datetime

from pydantic import ValidationError

from app.logging_config import get_logger
from app.models import Post
from app.prompts.extraction_prompt import (
    EXTRACTION_SCHEMA_NAME,
    EXTRACTION_SYSTEM_PROMPT,
    build_extraction_json_schema,
    build_extraction_user_prompt,
)
from app.schemas.analysis import ExtractionResult
from app.schemas.errors import ErrorCode
from app.services.ai_service import AIInvalidResponseError, AIService

logger = get_logger(__name__)

EMPTY_EXTRACTION = ExtractionResult(relevant=False, companies=[])


class ExtractionFailedError(Exception):
    """Raised when the LLM could not produce a valid extraction after a retry."""

    def __init__(self, message: str) -> None:
        self.code = ErrorCode.EXTRACTION_FAILED
        self.message = message
        super().__init__(message)


class ExtractionService:
    def __init__(self, ai_service: AIService) -> None:
        self._ai_service = ai_service
        self._json_schema = build_extraction_json_schema()

    async def extract_from_post(self, post: Post) -> ExtractionResult:
        return await self.extract(
            post.text,
            username=post.source.username if post.source else None,
            published_at=post.published_at,
        )

    async def extract(
        self,
        post_text: str,
        *,
        username: str | None = None,
        published_at: datetime | None = None,
    ) -> ExtractionResult:
        """Malformed output is retried once, then reported as a failure."""
        if not post_text.strip():
            return EMPTY_EXTRACTION

        for attempt, retry in enumerate((False, True), start=1):
            try:
                return await self._request_extraction(
                    post_text,
                    username=username,
                    published_at=published_at,
                    retry=retry,
                )
            except (AIInvalidResponseError, ValidationError) as exc:
                if retry:
                    raise ExtractionFailedError(
                        f"Extraction returned invalid data after {attempt} attempts."
                    ) from exc
                logger.warning("Extraction attempt %s returned invalid data, retrying", attempt)

        return EMPTY_EXTRACTION

    async def _request_extraction(
        self,
        post_text: str,
        *,
        username: str | None,
        published_at: datetime | None,
        retry: bool,
    ) -> ExtractionResult:
        payload = await self._ai_service.complete_json(
            system_prompt=EXTRACTION_SYSTEM_PROMPT,
            user_prompt=build_extraction_user_prompt(
                post_text,
                username=username,
                published_at=published_at,
                retry=retry,
            ),
            schema_name=EXTRACTION_SCHEMA_NAME,
            json_schema=self._json_schema,
        )
        return ExtractionResult.model_validate(payload)
