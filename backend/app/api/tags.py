"""Swagger tags used to group the API endpoints."""

from enum import StrEnum


class ApiTag(StrEnum):
    HEALTH = "health"
    AUTH = "auth"
    WATCHLIST = "watchlist"
    SETTINGS = "settings"
    SOURCES = "sources"
    POSTS = "posts"
    STOCKS = "stocks"
    SIGNALS = "signals"
    COLLECTION = "collection"
    DIGEST = "digest"
    HISTORY = "history"
    ANOMALIES = "anomalies"
