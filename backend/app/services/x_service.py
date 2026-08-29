"""X / Twitter API client.

The rest of the application depends only on the XService protocol. Credentials
come from configuration and are never logged.
"""

from __future__ import annotations

from datetime import datetime
from typing import Protocol, runtime_checkable

import httpx
from pydantic import BaseModel, Field

from app.config import Settings, get_settings
from app.logging_config import get_logger
from app.models import Source
from app.schemas.collection import XPost, XUser
from app.schemas.errors import ErrorCode
from app.services.common import normalize_username

logger = get_logger(__name__)


class XServiceError(Exception):
    def __init__(self, code: ErrorCode, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


class XCredentialsError(XServiceError):
    def __init__(self, message: str = "Invalid or missing X API credentials.") -> None:
        super().__init__(ErrorCode.X_CREDENTIALS_INVALID, message)


class XApiUnavailableError(XServiceError):
    def __init__(self, message: str = "X API is unavailable.") -> None:
        super().__init__(ErrorCode.X_API_UNAVAILABLE, message)


class XUserNotFoundError(XServiceError):
    def __init__(self, username: str) -> None:
        super().__init__(ErrorCode.X_USER_NOT_FOUND, f"X user @{username} was not found.")


class XConfigurationError(XServiceError):
    def __init__(self, message: str) -> None:
        super().__init__(ErrorCode.X_CONFIGURATION, message)


class _XApiUserData(BaseModel):
    id: str
    username: str
    name: str | None = None


class _XApiUserResponse(BaseModel):
    data: _XApiUserData | None = None


class _XApiTweetData(BaseModel):
    id: str
    text: str
    created_at: datetime | None = None


class _XApiTweetsResponse(BaseModel):
    data: list[_XApiTweetData] = Field(default_factory=list)


@runtime_checkable
class XService(Protocol):
    async def get_user_by_username(self, username: str) -> XUser: ...

    async def get_recent_posts(
        self,
        user_id: str,
        *,
        username: str,
        max_results: int | None = None,
    ) -> list[XPost]: ...

    async def get_posts_for_source(
        self,
        source: Source,
        *,
        max_results: int | None = None,
    ) -> list[XPost]: ...

    async def aclose(self) -> None: ...


class RealXService:
    """Live X API v2 client using app-only Bearer authentication."""

    def __init__(
        self,
        *,
        bearer_token: str,
        base_url: str,
        timeout_seconds: float,
        default_max_results: int,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        if not bearer_token.strip():
            raise XCredentialsError("X_BEARER_TOKEN is required for the real X API.")

        self._default_max_results = default_max_results
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers={
                "Authorization": f"Bearer {bearer_token}",
                "User-Agent": "StockIntelligence/0.1",
            },
            timeout=timeout_seconds,
        )

    async def __aenter__(self) -> RealXService:
        return self

    async def __aexit__(self, *_exc: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def get_user_by_username(self, username: str) -> XUser:
        normalized = normalize_username(username)
        logger.info("Resolving X username @%s", normalized)

        response = await self._request(
            "GET",
            f"/users/by/username/{normalized}",
            params={"user.fields": "id,name,username"},
            not_found_username=normalized,
        )
        payload = _XApiUserResponse.model_validate(response.json())
        if payload.data is None:
            raise XUserNotFoundError(normalized)

        return XUser(
            id=payload.data.id,
            username=normalize_username(payload.data.username),
            name=payload.data.name,
        )

    async def get_recent_posts(
        self,
        user_id: str,
        *,
        username: str,
        max_results: int | None = None,
    ) -> list[XPost]:
        limit = self._clamp_max_results(max_results)
        logger.info("Fetching recent posts for user_id=%s (max=%s)", user_id, limit)

        response = await self._request(
            "GET",
            f"/users/{user_id}/tweets",
            params={
                "max_results": str(limit),
                "tweet.fields": "created_at,lang,possibly_sensitive",
                "exclude": "retweets",
            },
        )
        payload = _XApiTweetsResponse.model_validate(response.json())
        handle = normalize_username(username)
        posts = [self._to_x_post(tweet, handle) for tweet in payload.data if tweet.created_at]
        logger.info("Fetched %s posts for @%s", len(posts), handle)
        return posts

    async def get_posts_for_source(
        self,
        source: Source,
        *,
        max_results: int | None = None,
    ) -> list[XPost]:
        user_id = source.x_user_id
        username = source.username
        if not user_id:
            user = await self.get_user_by_username(username)
            user_id = user.id
            username = user.username
        return await self.get_recent_posts(user_id, username=username, max_results=max_results)

    async def _request(
        self,
        method: str,
        path: str,
        *,
        not_found_username: str | None = None,
        **kwargs: object,
    ) -> httpx.Response:
        try:
            response = await self._client.request(method, path, **kwargs)  # type: ignore[arg-type]
        except httpx.TimeoutException as exc:
            raise XApiUnavailableError("X API request timed out.") from exc
        except httpx.HTTPError as exc:
            raise XApiUnavailableError("X API is unreachable.") from exc

        return self._raise_for_status(response, not_found_username=not_found_username)

    def _raise_for_status(
        self,
        response: httpx.Response,
        *,
        not_found_username: str | None = None,
    ) -> httpx.Response:
        if response.is_success:
            return response

        status = response.status_code
        if status in {401, 403}:
            raise XCredentialsError("X API rejected the bearer token.")
        if status == 404:
            if not_found_username is not None:
                raise XUserNotFoundError(not_found_username)
            raise XApiUnavailableError("X API resource was not found.")
        if status == 429:
            raise XApiUnavailableError("X API rate limit exceeded.")
        if status >= 500:
            raise XApiUnavailableError(f"X API returned HTTP {status}.")

        raise XApiUnavailableError(f"X API request failed with HTTP {status}.")

    def _clamp_max_results(self, max_results: int | None) -> int:
        value = max_results if max_results is not None else self._default_max_results
        return min(max(value, 5), 100)

    @staticmethod
    def _to_x_post(tweet: _XApiTweetData, username: str) -> XPost:
        assert tweet.created_at is not None
        return XPost(
            x_post_id=tweet.id,
            text=tweet.text,
            published_at=tweet.created_at,
            username=username,
            post_url=f"https://x.com/{username}/status/{tweet.id}",
        )


def create_x_service(settings: Settings | None = None) -> RealXService:
    """Build the configured X client. Mock mode is intentionally unsupported here."""
    resolved = settings or get_settings()
    if resolved.mock_x_api:
        raise XConfigurationError(
            "MOCK_X_API is enabled. Set MOCK_X_API=false and provide X_BEARER_TOKEN "
            "to use the real X API."
        )
    if not resolved.x_bearer_token:
        raise XCredentialsError("X_BEARER_TOKEN is required when MOCK_X_API=false.")

    return RealXService(
        bearer_token=resolved.x_bearer_token,
        base_url=resolved.x_api_base_url,
        timeout_seconds=resolved.x_api_timeout_seconds,
        default_max_results=resolved.x_posts_max_results,
    )
