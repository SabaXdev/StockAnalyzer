"""Domain enums shared by models, schemas, prompts and services."""

from enum import IntEnum, StrEnum


class Sentiment(StrEnum):
    """Potential impact of a claim on a company. Never a buy/sell instruction."""

    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"
    UNCLEAR = "unclear"


class InformationType(StrEnum):
    FACT = "fact"
    NEWS = "news"
    OPINION = "opinion"
    PREDICTION = "prediction"
    RUMOR = "rumor"
    SPECULATION = "speculation"
    ANALYSIS = "analysis"
    OTHER = "other"


class EvidenceQuality(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNKNOWN = "unknown"


class TimeHorizon(StrEnum):
    SHORT_TERM = "short_term"
    MEDIUM_TERM = "medium_term"
    LONG_TERM = "long_term"
    UNKNOWN = "unknown"


class ConfidenceBound(IntEnum):
    """Inclusive bounds of the AI confidence score."""

    MIN = 0
    MAX = 100


class ResponseFormat(StrEnum):
    """How the LLM is asked to guarantee JSON output.

    Providers without JSON-schema support can fall back to plain JSON mode.
    """

    JSON_SCHEMA = "json_schema"
    JSON_OBJECT = "json_object"


class ChatRole(StrEnum):
    SYSTEM = "system"
    USER = "user"


class TickerPlaceholder(StrEnum):
    """Values the LLM may emit when it has no real ticker; never persisted."""

    UNKNOWN = "UNKNOWN"
    UNCLEAR = "UNCLEAR"
    NONE = "NONE"
    NULL = "NULL"
    NA = "N/A"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    TBD = "TBD"
    PRIVATE = "PRIVATE"


class SourceType(StrEnum):
    X = "x"
    NEWS = "news"
    SEC = "sec"
    MARKET = "market"
    RATINGS = "ratings"


class DigestRunStatus(StrEnum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class AnomalyTriggerType(StrEnum):
    PRICE_MOVE = "price_move"
    VOLUME_SPIKE = "volume_spike"
    GAP = "gap"
    FILING = "filing"
    HALT = "halt"


class ItemSentiment(StrEnum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    MIXED = "mixed"
