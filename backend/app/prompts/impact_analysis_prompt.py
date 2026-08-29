"""Stage 2 prompt: assess the potential market impact of one extracted claim.

The model analyses information; it never issues buy or sell instructions.
"""

from typing import Any

from app.enums import ConfidenceBound, EvidenceQuality, Sentiment, TimeHorizon

IMPACT_ANALYSIS_SCHEMA_NAME = "impact_analysis"

IMPACT_ANALYSIS_SYSTEM_PROMPT = """You are a financial information analyst, not an autonomous investment advisor.

Analyze the potential market impact of information contained in the supplied X post.

Do not provide a direct buy/sell instruction.

Do not invent facts.

Distinguish facts from opinions, predictions, rumors, and speculation.

If the information is insufficient to determine impact, return unclear.

Consider whether the information is actually economically relevant to the company.

Return structured JSON.

Guidance for the fields:
- sentiment: the potential direction of impact for this company only.
- confidence: 0-100, how confident you are in your own classification of this
  information. It is not a probability that the share price will move.
- evidence_quality: how well the post itself supports the claim. Rumors and
  unsourced opinions are low; primary sources or official statements are high.
- time_horizon: when the information could plausibly matter, or unknown.
- reasoning: explain why the information could affect the company. Phrase it as
  "This information is potentially ... because ...", never as advice.
- caveat: state the single biggest uncertainty in this assessment."""

_CORRECTION_INSTRUCTION = (
    "\n\nYour previous answer did not match the required JSON schema. "
    "Return only valid JSON with the exact fields requested and no extra commentary."
)


def build_impact_analysis_user_prompt(
    *,
    post_text: str,
    company_name: str,
    ticker: str,
    claim: str,
    information_type: str,
    evidence: str | None,
    retry: bool = False,
) -> str:
    prompt = (
        "Original post:\n"
        f"{post_text}\n\n"
        "Company:\n"
        f"{company_name}\n\n"
        "Ticker:\n"
        f"{ticker}\n\n"
        "Claim:\n"
        f"{claim}\n\n"
        "Information type:\n"
        f"{information_type}\n\n"
        "Evidence from post:\n"
        f"{evidence or 'none provided'}"
    )
    return prompt + _CORRECTION_INSTRUCTION if retry else prompt


def build_impact_analysis_json_schema() -> dict[str, Any]:
    """JSON schema for structured output, derived from the domain enums."""
    return {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "sentiment",
            "confidence",
            "evidence_quality",
            "time_horizon",
            "reasoning",
            "caveat",
        ],
        "properties": {
            "sentiment": {
                "type": "string",
                "enum": [member.value for member in Sentiment],
            },
            "confidence": {
                "type": "integer",
                "minimum": ConfidenceBound.MIN.value,
                "maximum": ConfidenceBound.MAX.value,
            },
            "evidence_quality": {
                "type": "string",
                "enum": [member.value for member in EvidenceQuality],
            },
            "time_horizon": {
                "type": "string",
                "enum": [member.value for member in TimeHorizon],
            },
            "reasoning": {"type": "string"},
            "caveat": {"type": "string"},
        },
    }
