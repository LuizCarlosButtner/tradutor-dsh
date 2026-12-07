from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class ProviderConfig:
    name: str
    api_key: str
    model: str
    base_url: str = "https://api.deepseek.com/v1"
    timeout: int = 60
    max_retries: int = 3


class TranslationProvider(ABC):
    def __init__(self, config: ProviderConfig) -> None:
        self.config = config

    @abstractmethod
    async def translate(self, prompt: str, system_prompt: str = "") -> str: ...

    @abstractmethod
    async def validate_connection(self) -> bool: ...
