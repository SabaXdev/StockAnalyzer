"""Shared API error response schemas."""

from enum import StrEnum

from pydantic import BaseModel


class ErrorCode(StrEnum):
    SOURCE_NOT_FOUND = "source_not_found"
    POST_NOT_FOUND = "post_not_found"
    DUPLICATE_USERNAME = "duplicate_username"
    DUPLICATE_X_USER_ID = "duplicate_x_user_id"
    DUPLICATE_X_POST_ID = "duplicate_x_post_id"
    INVALID_SOURCE = "invalid_source"
    X_CREDENTIALS_INVALID = "x_credentials_invalid"
    X_API_UNAVAILABLE = "x_api_unavailable"
    X_USER_NOT_FOUND = "x_user_not_found"
    X_CONFIGURATION = "x_configuration"
    AI_CREDENTIALS_INVALID = "ai_credentials_invalid"
    AI_UNAVAILABLE = "ai_unavailable"
    AI_INVALID_RESPONSE = "ai_invalid_response"
    AI_CONFIGURATION = "ai_configuration"
    EXTRACTION_FAILED = "extraction_failed"
    ANALYSIS_FAILED = "analysis_failed"
    TICKER_NOT_FOUND = "ticker_not_found"
    USER_NOT_FOUND = "user_not_found"
    INVALID_CREDENTIALS = "invalid_credentials"
    DUPLICATE_EMAIL = "duplicate_email"
    WATCHLIST_ITEM_NOT_FOUND = "watchlist_item_not_found"
    DUPLICATE_TICKER = "duplicate_ticker"
    UNAUTHORIZED = "unauthorized"
    DIGEST_NOT_FOUND = "digest_not_found"


class ErrorResponse(BaseModel):
    detail: str
    code: ErrorCode
