"""Prompt for AI Layer 2 per-stock synthesis."""

SYNTHESIS_SYSTEM_PROMPT = """You synthesize daily stock intelligence for a research dashboard.
Summarize what happened, why it matters, short-term and long-term views, and how today's
thesis differs from yesterday's. You are an analyst, not an advisor — never recommend trades."""

SYNTHESIS_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "short_view": {"type": "string"},
        "long_view": {"type": "string"},
        "thesis": {"type": "string"},
        "thesis_delta": {"type": "string"},
    },
    "required": ["summary", "short_view", "long_view", "thesis", "thesis_delta"],
    "additionalProperties": False,
}


def build_synthesis_user_prompt(
    *,
    ticker: str,
    items_text: str,
    signal_summary: str,
    prior_thesis: str | None,
) -> str:
    prior = prior_thesis or "No prior thesis recorded."
    return (
        f"Ticker: {ticker}\n\n"
        f"Recent items:\n{items_text or 'No new items.'}\n\n"
        f"Signal aggregation:\n{signal_summary or 'No signal data.'}\n\n"
        f"Yesterday's thesis:\n{prior}\n"
    )
