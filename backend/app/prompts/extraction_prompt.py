"""Stage 1 prompt: identify companies and claims in an X post.

This stage only describes what the post says. It never judges whether the
information is good or bad for an investor; that is stage 2.
"""

from datetime import datetime
from typing import Any

from app.enums import InformationType

EXTRACTION_SCHEMA_NAME = "post_extraction"

EXTRACTION_SYSTEM_PROMPT = """You are a financial information extraction system.

Your only task is to identify publicly traded companies discussed in an X post and to
restate what the author claims about them.

Rules:
- Never invent ticker symbols, company names, facts, numbers, events or evidence.
- Only return a company when the ticker is explicitly stated or unambiguously implied.
- If the company is unclear, private, or not publicly traded, return no company.
- The claim must paraphrase what the author says, not what you believe to be true.
- Classify how the information is presented: fact, news, opinion, prediction, rumor,
  speculation, analysis or other.
- Treat "I heard", "rumor has it" or similar wording as rumor, not as fact.
- evidence_in_post must quote or closely paraphrase the part of the post that supports
  the claim. Use an empty string when the post offers no supporting evidence.
- Do not decide whether the information is bullish or bearish.
- Return only JSON matching the requested schema."""

_CORRECTION_INSTRUCTION = (
    "\n\nYour previous answer did not match the required JSON schema. "
    "Return only valid JSON with the exact fields requested and no extra commentary."
)


def build_extraction_user_prompt(
    post_text: str,
    *,
    username: str | None = None,
    published_at: datetime | None = None,
    retry: bool = False,
) -> str:
    author = f"@{username}" if username else "unknown"
    published = published_at.isoformat() if published_at else "unknown"

    prompt = (
        "Extract company-related information from the following X post.\n\n"
        f"Author: {author}\n"
        f"Published at: {published}\n"
        "Post:\n"
        f"\"\"\"\n{post_text}\n\"\"\""
    )
    return prompt + _CORRECTION_INSTRUCTION if retry else prompt


def build_extraction_json_schema() -> dict[str, Any]:
    """JSON schema for structured output, derived from the domain enums."""
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["relevant", "companies"],
        "properties": {
            "relevant": {
                "type": "boolean",
                "description": "True only when at least one public company is discussed.",
            },
            "companies": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": [
                        "ticker",
                        "company_name",
                        "claim",
                        "information_type",
                        "evidence_in_post",
                    ],
                    "properties": {
                        "ticker": {"type": "string"},
                        "company_name": {"type": "string"},
                        "claim": {"type": "string"},
                        "information_type": {
                            "type": "string",
                            "enum": [member.value for member in InformationType],
                        },
                        "evidence_in_post": {"type": "string"},
                    },
                },
            },
        },
    }
