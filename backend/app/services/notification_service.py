"""Telegram notification delivery."""

import httpx

from app.config import Settings, get_settings
from app.logging_config import get_logger
from app.models import AnomalyEvent, StockSynthesis

logger = get_logger(__name__)

TELEGRAM_API = "https://api.telegram.org"


class NotificationService:
    def __init__(self, *, settings: Settings | None = None, client: httpx.AsyncClient | None = None) -> None:
        self._settings = settings or get_settings()
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(timeout=30.0)

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def send_message(self, chat_id: str, text: str) -> bool:
        token = self._settings.telegram_bot_token
        if not token:
            logger.warning("TELEGRAM_BOT_TOKEN not set; skipping notification")
            return False
        url = f"{TELEGRAM_API}/bot{token}/sendMessage"
        try:
            response = await self._client.post(url, json={"chat_id": chat_id, "text": text[:4096]})
            response.raise_for_status()
            return True
        except httpx.HTTPError as exc:
            logger.error("Telegram send failed: %s", exc)
            return False

    async def send_digest(self, chat_id: str, syntheses: list[StockSynthesis]) -> bool:
        if not syntheses:
            return await self.send_message(chat_id, "Morning digest: no watchlist updates today.")
        lines = ["Morning digest"]
        for synthesis in syntheses:
            lines.append(
                f"\n*{synthesis.ticker}*\n{synthesis.summary}\n"
                f"Short: {synthesis.short_view}\nLong: {synthesis.long_view}"
            )
        return await self.send_message(chat_id, "\n".join(lines))

    async def send_anomaly_alert(self, chat_id: str, event: AnomalyEvent) -> bool:
        text = (
            f"Anomaly alert: {event.ticker}\n"
            f"Trigger: {event.trigger_type.value}\n"
            f"Severity: {event.severity}/10\n"
            f"{event.explanation}"
        )
        if event.sources:
            text += f"\nSources: {event.sources}"
        return await self.send_message(chat_id, text)
