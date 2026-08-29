"""Prompt for AI Layer 1 item scoring."""

SCORING_SYSTEM_PROMPT = """You score financial intelligence items for a research dashboard.
Return relevance (1-10), sentiment (positive/negative/neutral/mixed), and importance (1-10).
You are an analyst, not an advisor — never recommend buying or selling."""

SCORING_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "relevance": {"type": "integer", "minimum": 1, "maximum": 10},
        "sentiment": {
            "type": "string",
            "enum": ["positive", "negative", "neutral", "mixed"],
        },
        "importance": {"type": "integer", "minimum": 1, "maximum": 10},
        "reasoning": {"type": "string"},
    },
    "required": ["relevance", "sentiment", "importance", "reasoning"],
    "additionalProperties": False,
}


def build_scoring_user_prompt(item: object) -> str:
    return (
        f"Ticker: {getattr(item, 'ticker')}\n"
        f"Source: {getattr(item, 'source_type').value}\n"
        f"Title: {getattr(item, 'title') or 'N/A'}\n"
        f"Body:\n{getattr(item, 'body')}"
    )
