"""SEC EDGAR filings via data.sec.gov submissions API (8-K and Form 4)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import httpx

from app.collectors.base import CollectorItem, CollectorResult
from app.config import Settings, get_settings
from app.enums import SourceType
from app.logging_config import get_logger
from app.services.common import normalize_ticker

logger = get_logger(__name__)

SEC_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SEC_SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
TARGET_FORMS = {"8-K", "4"}


class SecCollector:
    def __init__(self, *, settings: Settings | None = None, client: httpx.AsyncClient | None = None) -> None:
        self._settings = settings or get_settings()
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            timeout=30.0,
            headers={
                "User-Agent": self._settings.sec_user_agent,
                "Accept": "application/json",
            },
        )
        self._ticker_to_cik: dict[str, str] | None = None

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def collect(self, tickers: list[str]) -> CollectorResult:
        result = CollectorResult()
        try:
            await self._ensure_ticker_map()
            cutoff = datetime.now(tz=UTC).date() - timedelta(days=7)
            for ticker in tickers:
                normalized = normalize_ticker(ticker)
                cik = self._lookup_cik(normalized)
                if cik is None:
                    result.errors.append(f"No SEC CIK found for {normalized}")
                    continue
                await self._collect_ticker(normalized, cik, cutoff, result)
        except httpx.HTTPError as exc:
            result.errors.append(f"SEC collector error: {exc}")
        finally:
            await self.aclose()

        logger.info("SEC collector produced %s items", len(result.items))
        return result

    async def _ensure_ticker_map(self) -> None:
        if self._ticker_to_cik is not None:
            return
        response = await self._client.get(SEC_TICKERS_URL)
        response.raise_for_status()
        payload = response.json()
        self._ticker_to_cik = {}
        for entry in payload.values():
            ticker = str(entry.get("ticker", "")).upper()
            cik = str(entry.get("cik_str", ""))
            if ticker and cik:
                self._ticker_to_cik[ticker] = cik.zfill(10)

    def _lookup_cik(self, ticker: str) -> str | None:
        assert self._ticker_to_cik is not None
        return self._ticker_to_cik.get(ticker)

    async def _collect_ticker(
        self,
        ticker: str,
        cik: str,
        cutoff_date: date,
        result: CollectorResult,
    ) -> None:
        url = SEC_SUBMISSIONS_URL.format(cik=cik)
        response = await self._client.get(url)
        if not response.is_success:
            result.errors.append(f"SEC submissions fetch failed for {ticker}: HTTP {response.status_code}")
            return

        data = response.json()
        recent = data.get("filings", {}).get("recent", {})
        forms = recent.get("form", [])
        dates = recent.get("filingDate", [])
        accession_numbers = recent.get("accessionNumber", [])
        primary_docs = recent.get("primaryDocument", [])

        added = 0
        for index, form in enumerate(forms):
            if form not in TARGET_FORMS:
                continue
            if added >= 5:
                break
            if index >= len(dates):
                break
            filed_at = datetime.fromisoformat(dates[index]).replace(tzinfo=UTC)
            if filed_at.date() < cutoff_date:
                continue

            accession = accession_numbers[index] if index < len(accession_numbers) else ""
            doc = primary_docs[index] if index < len(primary_docs) else ""
            accession_path = accession.replace("-", "")
            filing_url = (
                f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession_path}/{doc}"
                if accession and doc
                else f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik}&type={form}"
            )
            result.items.append(
                CollectorItem(
                    source_type=SourceType.SEC,
                    external_id=f"sec-{accession or f'{ticker}-{dates[index]}-{form}'}",
                    ticker=ticker,
                    title=f"{ticker} {form} filed {dates[index]}",
                    body=f"SEC {form} filing for {data.get('name', ticker)} on {dates[index]}.",
                    url=filing_url,
                    published_at=filed_at,
                    raw_payload={"form": form, "accession": accession, "cik": cik},
                )
            )
            added += 1
