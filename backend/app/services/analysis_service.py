"""Stage 2: assess the potential market impact of an extracted claim."""

from pydantic import ValidationError

from app.enums import Sentiment
from app.logging_config import get_logger
from app.prompts.impact_analysis_prompt import (
    IMPACT_ANALYSIS_SCHEMA_NAME,
    IMPACT_ANALYSIS_SYSTEM_PROMPT,
    build_impact_analysis_json_schema,
    build_impact_analysis_user_prompt,
)
from app.schemas.analysis import ExtractedCompany, ImpactAnalysisResult
from app.schemas.errors import ErrorCode
from app.services.ai_service import AIInvalidResponseError, AIService

logger = get_logger(__name__)


class AnalysisFailedError(Exception):
    """Raised when the LLM could not produce a valid analysis after a retry."""

    def __init__(self, message: str) -> None:
        self.code = ErrorCode.ANALYSIS_FAILED
        self.message = message
        super().__init__(message)


def build_potential_impact(sentiment: Sentiment, ticker: str) -> str:
    """Non-advisory phrasing of the result, stored for display."""
    if sentiment is Sentiment.UNCLEAR:
        return f"The potential impact on {ticker} is unclear."
    return f"This information is potentially {sentiment.value} for {ticker}."


class AnalysisService:
    def __init__(self, ai_service: AIService) -> None:
        self._ai_service = ai_service
        self._json_schema = build_impact_analysis_json_schema()

    async def analyze(
        self,
        company: ExtractedCompany,
        *,
        post_text: str,
    ) -> ImpactAnalysisResult:
        """Malformed output is retried once, then reported as a failure."""
        for attempt, retry in enumerate((False, True), start=1):
            try:
                return await self._request_analysis(company, post_text=post_text, retry=retry)
            except (AIInvalidResponseError, ValidationError) as exc:
                if retry:
                    raise AnalysisFailedError(
                        f"Impact analysis for {company.ticker} returned invalid data "
                        f"after {attempt} attempts."
                    ) from exc
                logger.warning(
                    "Impact analysis attempt %s for %s returned invalid data, retrying",
                    attempt,
                    company.ticker,
                )

        raise AnalysisFailedError(f"Impact analysis for {company.ticker} produced no result.")

    async def _request_analysis(
        self,
        company: ExtractedCompany,
        *,
        post_text: str,
        retry: bool,
    ) -> ImpactAnalysisResult:
        payload = await self._ai_service.complete_json(
            system_prompt=IMPACT_ANALYSIS_SYSTEM_PROMPT,
            user_prompt=build_impact_analysis_user_prompt(
                post_text=post_text,
                company_name=company.company_name,
                ticker=company.ticker,
                claim=company.claim,
                information_type=company.information_type.value,
                evidence=company.evidence_in_post,
                retry=retry,
            ),
            schema_name=IMPACT_ANALYSIS_SCHEMA_NAME,
            json_schema=self._json_schema,
        )
        return ImpactAnalysisResult.model_validate(payload)
