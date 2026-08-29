"""Collect recent posts from active sources and run both AI stages on new ones."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.logging_config import get_logger
from app.models import Post, Source, StockAnalysis
from app.schemas.analysis import ExtractedCompany, ImpactAnalysisResult
from app.schemas.collection import CollectionRunSummary, XPost
from app.services.ai_service import AIService, AIServiceError, create_ai_service
from app.services.analysis_service import (
    AnalysisFailedError,
    AnalysisService,
    build_potential_impact,
)
from app.services.extraction_service import ExtractionFailedError, ExtractionService
from app.services.x_service import (
    XService,
    XServiceError,
    create_x_service,
)

logger = get_logger(__name__)


class CollectionService:
    def __init__(
        self,
        session: AsyncSession,
        *,
        settings: Settings | None = None,
        x_service: XService | None = None,
        extraction_service: ExtractionService | None = None,
        analysis_service: AnalysisService | None = None,
    ) -> None:
        self._session = session
        self._settings = settings or get_settings()
        self._x_service = x_service
        self._extraction_service = extraction_service
        self._analysis_service = analysis_service

    async def run(self) -> CollectionRunSummary:
        logger.info("Starting collection")
        summary = CollectionRunSummary()

        x_service = self._x_service
        owned_x_service = None if x_service else create_x_service(self._settings)
        x_service = x_service or owned_x_service

        extraction_service = self._extraction_service
        analysis_service = self._analysis_service
        owned_ai_service: AIService | None = None
        if extraction_service is None or analysis_service is None:
            owned_ai_service = create_ai_service(self._settings)
            extraction_service = extraction_service or ExtractionService(owned_ai_service)
            analysis_service = analysis_service or AnalysisService(owned_ai_service)

        try:
            sources = list(
                await self._session.scalars(select(Source).where(Source.active.is_(True)))
            )
            summary.sources_processed = len(sources)

            new_posts: list[tuple[Source, Post]] = []
            for source in sources:
                try:
                    new_posts.extend(await self._collect_source(source, x_service, summary))
                except XServiceError as exc:
                    summary.failed += 1
                    summary.errors.append(f"@{source.username}: {exc.message}")
                    logger.error("Failed to collect source @%s: %s", source.username, exc.message)
                except Exception:
                    summary.failed += 1
                    summary.errors.append(f"@{source.username}: unexpected collection failure")
                    logger.exception("Unexpected failure collecting source @%s", source.username)

            await self._analyze_new_posts(
                new_posts,
                extraction_service,
                analysis_service,
                summary,
            )
        finally:
            if owned_x_service is not None:
                await owned_x_service.aclose()
            if owned_ai_service is not None:
                await owned_ai_service.aclose()

        logger.info(
            "Collection finished: sources=%s posts_found=%s new_posts=%s relevant_posts=%s "
            "stock_analyses_created=%s failed=%s",
            summary.sources_processed,
            summary.posts_found,
            summary.new_posts,
            summary.relevant_posts,
            summary.stock_analyses_created,
            summary.failed,
        )
        return summary

    async def _collect_source(
        self,
        source: Source,
        x_service: XService,
        summary: CollectionRunSummary,
    ) -> list[tuple[Source, Post]]:
        logger.info("Processing source @%s", source.username)

        await self._ensure_x_user_id(source, x_service)
        posts = await x_service.get_posts_for_source(
            source,
            max_results=self._settings.x_posts_max_results,
        )
        summary.posts_found += len(posts)
        logger.info("Fetched %s posts for @%s", len(posts), source.username)

        created = await self._save_new_posts(source, posts)
        summary.new_posts += len(created)
        logger.info("Found %s new posts for @%s", len(created), source.username)
        return [(source, post) for post in created]

    async def _ensure_x_user_id(self, source: Source, x_service: XService) -> None:
        if source.x_user_id:
            return

        user = await x_service.get_user_by_username(source.username)
        source.x_user_id = user.id
        if not source.display_name and user.name:
            source.display_name = user.name
        source.updated_at = datetime.now(tz=UTC)
        await self._session.commit()
        logger.info("Resolved @%s to x_user_id=%s", source.username, user.id)

    async def _save_new_posts(self, source: Source, posts: list[XPost]) -> list[Post]:
        if not posts:
            return []

        x_post_ids = [post.x_post_id for post in posts]
        existing = set(
            await self._session.scalars(select(Post.x_post_id).where(Post.x_post_id.in_(x_post_ids)))
        )

        created: list[Post] = []
        now = datetime.now(tz=UTC)
        for post in posts:
            if post.x_post_id in existing:
                continue
            model = Post(
                source_id=source.id,
                x_post_id=post.x_post_id,
                text=post.text,
                post_url=post.post_url,
                published_at=post.published_at,
                collected_at=now,
            )
            self._session.add(model)
            existing.add(post.x_post_id)
            created.append(model)

        if created:
            await self._session.commit()
        return created

    async def _analyze_new_posts(
        self,
        new_posts: list[tuple[Source, Post]],
        extraction_service: ExtractionService,
        analysis_service: AnalysisService,
        summary: CollectionRunSummary,
    ) -> None:
        """Only newly stored posts are sent to the LLM, never the whole history."""
        for source, post in new_posts:
            logger.info("Analyzing post %s", post.x_post_id)
            try:
                extraction = await extraction_service.extract(
                    post.text,
                    username=source.username,
                    published_at=post.published_at,
                )
            except (ExtractionFailedError, AIServiceError) as exc:
                summary.failed += 1
                summary.errors.append(f"post {post.x_post_id}: {exc.message}")
                logger.error("Failed to analyze post %s: %s", post.x_post_id, exc.message)
                continue
            except Exception:
                summary.failed += 1
                summary.errors.append(f"post {post.x_post_id}: unexpected extraction failure")
                logger.exception("Failed to analyze post %s", post.x_post_id)
                continue

            if not extraction.relevant:
                logger.info("Post %s is not relevant to a public company", post.x_post_id)
                continue

            summary.relevant_posts += 1
            await self._analyze_companies(post, extraction.companies, analysis_service, summary)

    async def _analyze_companies(
        self,
        post: Post,
        companies: list[ExtractedCompany],
        analysis_service: AnalysisService,
        summary: CollectionRunSummary,
    ) -> None:
        """Stage 2 runs once per extracted company, never for irrelevant posts."""
        created = 0
        for company in companies:
            try:
                impact = await analysis_service.analyze(company, post_text=post.text)
            except (AnalysisFailedError, AIServiceError) as exc:
                summary.failed += 1
                summary.errors.append(f"post {post.x_post_id} / {company.ticker}: {exc.message}")
                logger.error(
                    "Failed to analyze %s in post %s: %s",
                    company.ticker,
                    post.x_post_id,
                    exc.message,
                )
                continue
            except Exception:
                summary.failed += 1
                summary.errors.append(
                    f"post {post.x_post_id} / {company.ticker}: unexpected analysis failure"
                )
                logger.exception("Failed to analyze %s in post %s", company.ticker, post.x_post_id)
                continue

            self._session.add(self._build_analysis(post, company, impact))
            created += 1
            logger.info(
                "Detected %s / %s (confidence=%s, evidence=%s) in post %s",
                company.ticker,
                impact.sentiment.value,
                impact.confidence,
                impact.evidence_quality.value,
                post.x_post_id,
            )

        if created:
            await self._session.commit()
            summary.stock_analyses_created += created

    @staticmethod
    def _build_analysis(
        post: Post,
        company: ExtractedCompany,
        impact: ImpactAnalysisResult,
    ) -> StockAnalysis:
        return StockAnalysis(
            post_id=post.id,
            ticker=company.ticker,
            company_name=company.company_name,
            relevant=True,
            sentiment=impact.sentiment,
            confidence=impact.confidence,
            information_type=company.information_type,
            evidence_quality=impact.evidence_quality,
            time_horizon=impact.time_horizon,
            claim=company.claim,
            evidence_in_post=company.evidence_in_post,
            potential_impact=build_potential_impact(impact.sentiment, company.ticker),
            reasoning=impact.reasoning,
            caveat=impact.caveat,
        )
