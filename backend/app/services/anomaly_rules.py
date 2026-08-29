"""Deterministic anomaly detection rules (no LLM)."""

from dataclasses import dataclass

from app.enums import AnomalyTriggerType
from app.models import PriceSnapshot, WatchlistItem


@dataclass(frozen=True)
class QuoteSnapshot:
    close: float
    open: float | None
    previous_close: float | None
    volume: int
    change_pct: float | None


@dataclass(frozen=True)
class AnomalyHit:
    trigger_type: AnomalyTriggerType
    price_change_pct: float | None
    volume_ratio: float | None
    gap_pct: float | None
    severity_hint: int


def build_quote(raw: dict) -> QuoteSnapshot | None:
    close = raw.get("c")
    if close is None or close == 0:
        return None
    return QuoteSnapshot(
        close=float(close),
        open=float(raw["o"]) if raw.get("o") else None,
        previous_close=float(raw["pc"]) if raw.get("pc") else None,
        volume=int(raw.get("v") or 0),
        change_pct=float(raw["dp"]) if raw.get("dp") is not None else None,
    )


@dataclass(frozen=True)
class WatchlistThresholds:
    ticker: str
    alert_threshold_pct: float
    alert_volume_multiplier: float
    gap_threshold_pct: float


def merge_watchlist_thresholds(items: list[WatchlistItem]) -> dict[str, WatchlistThresholds]:
    merged: dict[str, WatchlistThresholds] = {}
    for item in items:
        ticker = item.ticker.upper()
        current = merged.get(ticker)
        if current is None:
            merged[ticker] = WatchlistThresholds(
                ticker=ticker,
                alert_threshold_pct=item.alert_threshold_pct,
                alert_volume_multiplier=item.alert_volume_multiplier,
                gap_threshold_pct=item.gap_threshold_pct,
            )
            continue
        merged[ticker] = WatchlistThresholds(
            ticker=ticker,
            alert_threshold_pct=min(current.alert_threshold_pct, item.alert_threshold_pct),
            alert_volume_multiplier=min(current.alert_volume_multiplier, item.alert_volume_multiplier),
            gap_threshold_pct=min(current.gap_threshold_pct, item.gap_threshold_pct),
        )
    return merged


def evaluate_rules(
    thresholds: WatchlistThresholds,
    quote: QuoteSnapshot,
    prior: PriceSnapshot | None,
    *,
    has_recent_filing: bool,
) -> AnomalyHit | None:
    hits: list[AnomalyHit] = []

    if has_recent_filing:
        hits.append(
            AnomalyHit(
                trigger_type=AnomalyTriggerType.FILING,
                price_change_pct=None,
                volume_ratio=None,
                gap_pct=None,
                severity_hint=8,
            )
        )

    if prior is not None and prior.close > 0:
        move_pct = ((quote.close - prior.close) / prior.close) * 100
        if abs(move_pct) >= thresholds.alert_threshold_pct:
            hits.append(
                AnomalyHit(
                    trigger_type=AnomalyTriggerType.PRICE_MOVE,
                    price_change_pct=round(move_pct, 2),
                    volume_ratio=None,
                    gap_pct=None,
                    severity_hint=_move_severity(move_pct, thresholds.alert_threshold_pct),
                )
            )

        if quote.volume > 0 and prior.volume > 0:
            volume_ratio = quote.volume / prior.volume
            if volume_ratio >= thresholds.alert_volume_multiplier:
                hits.append(
                    AnomalyHit(
                        trigger_type=AnomalyTriggerType.VOLUME_SPIKE,
                        price_change_pct=round(move_pct, 2) if prior else None,
                        volume_ratio=round(volume_ratio, 2),
                        gap_pct=None,
                        severity_hint=_volume_severity(volume_ratio, thresholds.alert_volume_multiplier),
                    )
                )

    gap_pct = _gap_percent(quote)
    if gap_pct is not None and abs(gap_pct) >= thresholds.gap_threshold_pct:
        hits.append(
            AnomalyHit(
                trigger_type=AnomalyTriggerType.GAP,
                price_change_pct=quote.change_pct,
                volume_ratio=None,
                gap_pct=round(gap_pct, 2),
                severity_hint=_move_severity(gap_pct, thresholds.gap_threshold_pct),
            )
        )

    if not hits:
        return None
    return max(hits, key=lambda hit: hit.severity_hint)


def _gap_percent(quote: QuoteSnapshot) -> float | None:
    if quote.open is None:
        return None
    base = quote.previous_close or quote.open
    if base == 0:
        return None
    return ((quote.open - base) / base) * 100


def _move_severity(move_pct: float, threshold: float) -> int:
    ratio = abs(move_pct) / max(threshold, 0.01)
    return min(10, max(3, int(ratio * 3)))


def _volume_severity(ratio: float, threshold: float) -> int:
    factor = ratio / max(threshold, 1.0)
    return min(10, max(3, int(factor * 3)))
