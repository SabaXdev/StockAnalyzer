"""LLM access behind a provider abstraction.

Every AI call in the application goes through this module. The endpoint, model
and output format come from configuration; the API key is never logged.
"""

from __future__ import annotations

import json
from typing import Any, Protocol, runtime_checkable

import httpx

from app.config import Settings, get_settings
from app.enums import ChatRole, ResponseFormat
from app.logging_config import get_logger
from app.schemas.errors import ErrorCode

logger = get_logger(__name__)

CHAT_COMPLETIONS_PATH = "/chat/completions"


class AIServiceError(Exception):
    def __init__(self, code: ErrorCode, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


class AICredentialsError(AIServiceError):
    def __init__(self, message: str = "Invalid or missing LLM API credentials.") -> None:
        super().__init__(ErrorCode.AI_CREDENTIALS_INVALID, message)


class AIUnavailableError(AIServiceError):
    def __init__(self, message: str = "The LLM provider is unavailable.") -> None:
        super().__init__(ErrorCode.AI_UNAVAILABLE, message)


class AIInvalidResponseError(AIServiceError):
    def __init__(self, message: str = "The LLM returned malformed output.") -> None:
        super().__init__(ErrorCode.AI_INVALID_RESPONSE, message)


class AIConfigurationError(AIServiceError):
    def __init__(self, message: str) -> None:
        super().__init__(ErrorCode.AI_CONFIGURATION, message)


@runtime_checkable
class AIService(Protocol):
    async def complete_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema_name: str,
        json_schema: dict[str, Any],
    ) -> dict[str, Any]: ...

    async def aclose(self) -> None: ...


class OpenAICompatibleAIService:
    """Chat-completions client for any OpenAI-compatible endpoint."""

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model: str,
        timeout_seconds: float,
        response_format: ResponseFormat,
        max_output_tokens: int,
        temperature: float | None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        if not api_key.strip():
            raise AICredentialsError("OPENAI_API_KEY is required.")

        self._model = model
        self._response_format = response_format
        self._max_output_tokens = max_output_tokens
        self._temperature = temperature
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "User-Agent": "StockIntelligence/0.1",
            },
            timeout=timeout_seconds,
        )

    async def __aenter__(self) -> OpenAICompatibleAIService:
        return self

    async def __aexit__(self, *_exc: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def complete_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema_name: str,
        json_schema: dict[str, Any],
    ) -> dict[str, Any]:
        payload = self._build_payload(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema_name=schema_name,
            json_schema=json_schema,
        )
        logger.debug("Calling LLM model=%s schema=%s", self._model, schema_name)

        response = await self._post(CHAT_COMPLETIONS_PATH, payload)
        return self._parse_json_content(response)

    def _build_payload(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema_name: str,
        json_schema: dict[str, Any],
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": [
                {"role": ChatRole.SYSTEM.value, "content": system_prompt},
                {"role": ChatRole.USER.value, "content": user_prompt},
            ],
            "max_completion_tokens": self._max_output_tokens,
            "response_format": self._build_response_format(schema_name, json_schema),
        }
        if self._temperature is not None:
            payload["temperature"] = self._temperature
        return payload

    def _build_response_format(
        self,
        schema_name: str,
        json_schema: dict[str, Any],
    ) -> dict[str, Any]:
        if self._response_format is ResponseFormat.JSON_OBJECT:
            return {"type": ResponseFormat.JSON_OBJECT.value}

        return {
            "type": ResponseFormat.JSON_SCHEMA.value,
            "json_schema": {
                "name": schema_name,
                "strict": True,
                "schema": json_schema,
            },
        }

    async def _post(self, path: str, payload: dict[str, Any]) -> httpx.Response:
        try:
            response = await self._client.post(path, json=payload)
        except httpx.TimeoutException as exc:
            raise AIUnavailableError("LLM request timed out.") from exc
        except httpx.HTTPError as exc:
            raise AIUnavailableError("LLM provider is unreachable.") from exc

        return self._raise_for_status(response)

    def _raise_for_status(self, response: httpx.Response) -> httpx.Response:
        if response.is_success:
            return response

        status = response.status_code
        if status in {401, 403}:
            raise AICredentialsError("The LLM provider rejected the API key.")
        if status == 404:
            raise AIConfigurationError(
                f"LLM endpoint or model '{self._model}' was not found. Check OPENAI_MODEL "
                "and OPENAI_BASE_URL."
            )
        if status == 429:
            raise AIUnavailableError("LLM rate limit exceeded.")
        if status >= 500:
            raise AIUnavailableError(f"LLM provider returned HTTP {status}.")

        raise AIConfigurationError(f"LLM request failed with HTTP {status}.")

    def _parse_json_content(self, response: httpx.Response) -> dict[str, Any]:
        try:
            body = response.json()
            choice = body["choices"][0]
            content = choice["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise AIInvalidResponseError("LLM response had an unexpected structure.") from exc

        if not content:
            raise AIInvalidResponseError("LLM returned an empty message.")

        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            raise AIInvalidResponseError("LLM content was not valid JSON.") from exc

        if not isinstance(parsed, dict):
            raise AIInvalidResponseError("LLM content was not a JSON object.")
        return parsed


def create_ai_service(settings: Settings | None = None) -> OpenAICompatibleAIService:
    resolved = settings or get_settings()
    if not resolved.openai_api_key:
        raise AICredentialsError("OPENAI_API_KEY is required for AI analysis.")

    return OpenAICompatibleAIService(
        api_key=resolved.openai_api_key,
        base_url=resolved.openai_base_url,
        model=resolved.openai_model,
        timeout_seconds=resolved.openai_timeout_seconds,
        response_format=resolved.openai_response_format,
        max_output_tokens=resolved.openai_max_output_tokens,
        temperature=resolved.openai_temperature,
    )
