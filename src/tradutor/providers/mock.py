from tradutor.providers.base import ProviderConfig, TranslationProvider


class MockProvider(TranslationProvider):
    def __init__(
        self,
        config: ProviderConfig | None = None,
        response_map: dict[str, str] | None = None,
    ) -> None:
        if config is None:
            config = ProviderConfig(name="mock", api_key="mock-key", model="mock-model")
        super().__init__(config)
        self.response_map = response_map or {}
        self.calls: list[dict[str, str]] = []

    async def translate(self, prompt: str, system_prompt: str = "") -> str:
        self.calls.append({"prompt": prompt, "system_prompt": system_prompt})
        if prompt in self.response_map:
            return self.response_map[prompt]
        return f"[MOCK TRANSLATED] {prompt}"

    async def validate_connection(self) -> bool:
        return True
