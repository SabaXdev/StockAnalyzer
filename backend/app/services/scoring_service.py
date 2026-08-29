"""AI Layer 1: score normalized items for relevance, sentiment, and importance."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.logging_config import get_logger
from app.models import Item, ItemScore
from app.enums import ItemSentiment
from app.prompts.scoring_prompt import SCORING_JSON_SCHEMA, SCORING_SYSTEM_PROMPT, build_scoring_user_prompt
from app.services.ai_service import AIService, AIServiceError, create_ai_service
from app.config import Settings, get_settings

logger = get_logger(__name__)

VALID_SENTIMENTS = {member.value for member in ItemSentiment}


class ScoringService:
    def __init__(
        self,
        session: AsyncSession,
        *,
        settings: Settings | None = None,
        ai_service: AIService | None = None,
    ) -> None:
        self._session = session
        self._settings = settings or get_settings()
        self._ai_service = ai_service

    async def score_items(self, items: list[Item]) -> int:
        if not items:
            return 0

        ai_service = self._ai_service or create_ai_service(self._settings)
        owned = self._ai_service is None
        scored = 0
        item_ids = [item.id for item in items]
        already_scored = set(
            await self._session.scalars(
                select(ItemScore.item_id).where(ItemScore.item_id.in_(item_ids))
            )
        )
        try:
            for item in items:
                if item.id in already_scored:
                    continue
                try:
                    result = await self._score_one(ai_service, item)
                except AIServiceError as exc:
                    logger.error("Failed to score item %s: %s", item.id, exc.message)
                    continue
                self._session.add(
                    ItemScore(
                        item_id=item.id,
                        relevance=result["relevance"],
                        sentiment=ItemSentiment(result["sentiment"]),
                        importance=result["importance"],
                        reasoning=result.get("reasoning"),
                    )
                )
                scored += 1
            if scored:
                await self._session.commit()
        finally:
            if owned:
                await ai_service.aclose()
        return scored

    async def _score_one(self, ai_service: AIService, item: Item) -> dict[str, Any]:
        parsed = await ai_service.complete_json(
            system_prompt=SCORING_SYSTEM_PROMPT,
            user_prompt=build_scoring_user_prompt(item),
            schema_name="item_score",
            json_schema=SCORING_JSON_SCHEMA,
        )
        relevance = int(parsed["relevance"])
        importance = int(parsed["importance"])
        sentiment = str(parsed["sentiment"]).lower()
        if sentiment not in VALID_SENTIMENTS:
            sentiment = ItemSentiment.NEUTRAL.value
        return {
            "relevance": max(1, min(10, relevance)),
            "importance": max(1, min(10, importance)),
            "sentiment": sentiment,
            "reasoning": parsed.get("reasoning"),
        }
