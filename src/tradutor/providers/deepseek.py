import asyncio

import httpx

from tradutor.providers.base import ProviderConfig, TranslationProvider
from tradutor.utils.logging import get_logger

logger = get_logger("tradutor.providers.deepseek")

RETRYABLE_STATUS_CODES = {429, 500, 502, 503}


class DeepSeekError(Exception):
    pass


class DeepSeekAuthError(DeepSeekError):
    pass


class DeepSeekRateLimitError(DeepSeekError):
    pass


class DeepSeekProvider(TranslationProvider):
    def __init__(self, config: ProviderConfig) -> None:
        super().__init__(config)
        self._client = httpx.AsyncClient(
            base_url=config.base_url,
            headers={
                "Authorization": f"Bearer {config.api_key}",
                "Content-Type": "application/json",
            },
            timeout=config.timeout,
        )

    async def translate(self, prompt: str, system_prompt: str = "") -> str:
        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        body = {
            "model": self.config.model,
            "messages": messages,
            "temperature": 0.3,
        }

        response = await self._request_with_retry("/chat/completions", body)
        return response["choices"][0]["message"]["content"]

    async def validate_connection(self) -> bool:
        try:
            resp = await self._client.get("/models")
            return resp.status_code == 200
        except httpx.HTTPError:
            return False

    async def _request_with_retry(self, endpoint: str, body: dict) -> dict:
        last_error: Exception | None = None

        for attempt in range(self.config.max_retries + 1):
            try:
                resp = await self._client.post(endpoint, json=body)

                if resp.status_code == 401:
                    raise DeepSeekAuthError("Invalid API key or unauthorized access")

                if resp.status_code == 429:
                    if attempt == self.config.max_retries:
                        raise DeepSeekRateLimitError("Rate limit exceeded after all retries")
                    wait = 2 ** attempt
                    logger.warning(f"Rate limited, retrying in {wait}s (attempt {attempt + 1})")
                    await asyncio.sleep(wait)
                    continue

                if resp.status_code in RETRYABLE_STATUS_CODES:
                    if attempt == self.config.max_retries:
                        resp.raise_for_status()
                    wait = 2 ** attempt
                    logger.warning(f"Server error {resp.status_code}, retrying in {wait}s")
                    await asyncio.sleep(wait)
                    continue

                resp.raise_for_status()
                return resp.json()

            except (httpx.ConnectError, httpx.ReadTimeout) as exc:
                last_error = exc
                if attempt == self.config.max_retries:
                    raise DeepSeekError(f"Connection failed after {self.config.max_retries + 1} attempts") from exc
                wait = 2 ** attempt
                logger.warning(f"Connection error, retrying in {wait}s: {exc}")
                await asyncio.sleep(wait)

        raise DeepSeekError("Exhausted retries") from last_error

    async def close(self) -> None:
        await self._client.aclose()
