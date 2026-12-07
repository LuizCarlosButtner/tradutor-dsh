from __future__ import annotations

from tradutor.core.input_normalizer import NormalizedInput
from tradutor.core.context_engine import ContextEngine


FORMAT_TO_PROFILE: dict[str, str] = {
    "markdown": "documentation",
    "json": "code",
    "yaml": "code",
    "html": "documentation",
    "code": "code",
    "plain": "general",
}

DOMAIN_TO_PROFILE: dict[str, str] = {
    "web": "technical",
    "devops": "technical",
    "database": "technical",
    "security": "technical",
    "mobile": "technical",
    "data_science": "technical",
}


class StrategyEngine:
    def __init__(self) -> None:
        self._context_engine = ContextEngine()

    def detect_profile(self, normalized: NormalizedInput) -> str:
        domains = self._context_engine._detect_domains(normalized.text)

        if domains:
            for domain in domains:
                if domain in DOMAIN_TO_PROFILE:
                    return DOMAIN_TO_PROFILE[domain]

        return FORMAT_TO_PROFILE.get(normalized.format, "general")

    def detect_strategy(self, normalized: NormalizedInput) -> str:
        profile = self.detect_profile(normalized)
        strategy_map = {
            "technical": "technical",
            "documentation": "documentation",
            "code": "code",
            "general": "natural",
            "marketing": "natural",
        }
        return strategy_map.get(profile, "natural")
