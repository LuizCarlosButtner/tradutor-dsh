from __future__ import annotations

import asyncio
import os
from pathlib import Path

import yaml

from tradutor.core.pipeline import TranslationPipeline, TranslationResult
from tradutor.providers.base import ProviderConfig
from tradutor.providers.deepseek import DeepSeekProvider
from tradutor.providers.mock import MockProvider


class Translator:
    def __init__(self, config_path: str = "config.yaml") -> None:
        self._config = self._load_config(config_path)
        self._provider = self._create_provider()
        self._pipeline = TranslationPipeline(
            provider=self._provider,
            config=self._config,
        )

    def _load_config(self, config_path: str) -> dict:
        path = Path(config_path)
        if not path.exists():
            return {}

        raw = path.read_text(encoding="utf-8")
        config = yaml.safe_load(raw) or {}

        # Resolve env vars in provider config
        provider = config.get("provider", {})
        api_key = provider.get("api_key", "")
        if api_key.startswith("${") and api_key.endswith("}"):
            env_var = api_key[2:-1]
            provider["api_key"] = os.environ.get(env_var, "")

        return config

    def _create_provider(self):
        provider_cfg = self._config.get("provider", {})
        name = provider_cfg.get("name", "mock")

        if name == "deepseek":
            config = ProviderConfig(
                name="deepseek",
                api_key=provider_cfg.get("api_key", ""),
                model=provider_cfg.get("model", "deepseek-chat"),
                base_url=provider_cfg.get("base_url", "https://api.deepseek.com/v1"),
                timeout=provider_cfg.get("timeout", 60),
                max_retries=provider_cfg.get("max_retries", 3),
            )
            return DeepSeekProvider(config)

        return MockProvider()

    async def translate(
        self,
        text: str,
        target: str | None = None,
        source: str | None = None,
        profile: str | None = None,
    ) -> TranslationResult:
        return await self._pipeline.translate(text, target, source, profile)

    async def translate_file(
        self,
        path: str,
        target: str | None = None,
        source: str | None = None,
        profile: str | None = None,
    ) -> TranslationResult:
        content = Path(path).read_text(encoding="utf-8")
        return await self.translate(content, target, source, profile)

    async def translate_batch(
        self,
        texts: list[str],
        target: str | None = None,
        source: str | None = None,
        profile: str | None = None,
    ) -> list[TranslationResult]:
        tasks = [self.translate(t, target, source, profile) for t in texts]
        return await asyncio.gather(*tasks)

    def translate_sync(
        self,
        text: str,
        target: str | None = None,
        source: str | None = None,
        profile: str | None = None,
    ) -> TranslationResult:
        return asyncio.run(self.translate(text, target, source, profile))
