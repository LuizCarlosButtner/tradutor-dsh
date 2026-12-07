from __future__ import annotations

import json
from dataclasses import dataclass, field, fields
from pathlib import Path


@dataclass
class TranslationProfile:
    name: str = "general"
    source_language: str = "auto"
    target_language: str = "pt-BR"
    tone: str = "neutral"
    preserve_markdown: bool = True
    preserve_code: bool = True
    preserve_urls: bool = True
    preserve_placeholders: bool = True
    terminology_mode: str = "strict"
    strategy: str = "natural"
    additional_instructions: str = ""


class ProfileLoader:
    def __init__(self, profiles_dir: str = "profiles"):
        self._dir = Path(profiles_dir)

    def load(self, name: str) -> TranslationProfile:
        path = self._dir / f"{name}.json"
        if not path.exists():
            return TranslationProfile(name=name)
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        valid_keys = {fld.name for fld in fields(TranslationProfile)}
        filtered = {k: v for k, v in data.items() if k in valid_keys}
        return TranslationProfile(**filtered)

    def list_profiles(self) -> list[str]:
        if not self._dir.exists():
            return []
        return sorted(p.stem for p in self._dir.glob("*.json"))
