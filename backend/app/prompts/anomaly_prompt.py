"""Prompt for anomaly move explanations."""

ANOMALY_SYSTEM_PROMPT = """You explain unusual stock price or volume moves for alert notifications.
Assess likely cause, severity (1-10), and whether the move is likely good or bad for holders.
Cite sources when available. You are an analyst, not an advisor."""

ANOMALY_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "explanation": {"type": "string"},
        "severity": {"type": "integer", "minimum": 1, "maximum": 10},
        "assessment": {"type": "string", "enum": ["good", "bad", "neutral", "unclear"]},
        "sources_summary": {"type": "string"},
    },
    "required": ["explanation", "severity", "assessment", "sources_summary"],
    "additionalProperties": False,
}


def build_anomaly_user_prompt(
    *,
    ticker: str,
    trigger_type: str,
    price_change_pct: float | None,
    volume_ratio: float | None,
    context_items: str,
    prior_thesis: str | None,
) -> str:
    return (
        f"Ticker: {ticker}\n"
        f"Trigger: {trigger_type}\n"
        f"Price change %: {price_change_pct}\n"
        f"Volume ratio vs baseline: {volume_ratio}\n\n"
        f"Recent context:\n{context_items or 'No recent items.'}\n\n"
        f"Prior thesis:\n{prior_thesis or 'None.'}\n"
    )
