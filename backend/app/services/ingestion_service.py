"""Dedup and persist normalized collector output."""

import hashlib

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.collectors.base import CollectorItem
from app.enums import SourceType
from app.logging_config import get_logger
from app.models import Item

logger = get_logger(__name__)


class IngestionService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def ingest(self, items: list[CollectorItem]) -> list[Item]:
        if not items:
            return []

        keys = {(item.source_type, item.external_id) for item in items}
        source_types = {key[0] for key in keys}
        external_ids = {key[1] for key in keys}
        url_hashes = {
            self._url_hash(item.url) for item in items if item.url
        }

        existing_rows = await self._session.execute(
            select(Item.source_type, Item.external_id, Item.url).where(
                Item.source_type.in_(source_types),
                Item.external_id.in_(external_ids),
            )
        )
        existing_keys = {(row[0], row[1]) for row in existing_rows.all()}
        existing_url_hashes = {
            self._url_hash(row[2]) for row in existing_rows.all() if row[2]
        }

        if url_hashes:
            url_rows = await self._session.scalars(
                select(Item.url).where(Item.url.is_not(None)).limit(5000)
            )
            existing_url_hashes.update(
                self._url_hash(url) for url in url_rows if url
            )

        created: list[Item] = []
        seen_urls: set[str] = set(existing_url_hashes)
        for collector_item in items:
            key = (collector_item.source_type, collector_item.external_id)
            if key in existing_keys:
                continue

            url_hash = self._url_hash(collector_item.url) if collector_item.url else None
            if url_hash and url_hash in seen_urls:
                continue

            model = Item(
                source_type=collector_item.source_type,
                external_id=collector_item.external_id,
                ticker=collector_item.ticker,
                title=collector_item.title,
                body=collector_item.body,
                url=collector_item.url,
                published_at=collector_item.published_at,
                post_id=collector_item.post_id,
                raw_payload=collector_item.raw_payload or None,
            )
            self._session.add(model)
            existing_keys.add(key)
            if url_hash:
                seen_urls.add(url_hash)
            created.append(model)

        if created:
            await self._session.commit()
            for model in created:
                await self._session.refresh(model)
            logger.info("Ingested %s new items (skipped %s duplicates)", len(created), len(items) - len(created))
        return created

    async def list_recent_for_ticker(
        self,
        ticker: str,
        *,
        hours: int = 24,
        source_type: SourceType | None = None,
    ) -> list[Item]:
        from datetime import UTC, datetime, timedelta
        from sqlalchemy.orm import joinedload

        cutoff = datetime.now(tz=UTC) - timedelta(hours=hours)
        statement = (
            select(Item)
            .options(joinedload(Item.score))
            .where(Item.ticker == ticker.upper(), Item.published_at >= cutoff)
        )
        if source_type is not None:
            statement = statement.where(Item.source_type == source_type)
        statement = statement.order_by(Item.published_at.desc())
        return list(await self._session.scalars(statement))

    @staticmethod
    def _url_hash(url: str | None) -> str | None:
        if not url:
            return None
        return hashlib.sha256(url.strip().lower().encode()).hexdigest()
