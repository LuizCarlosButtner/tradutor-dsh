from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path


@dataclass
class TMEntry:
    source: str
    translation: str
    source_lang: str
    target_lang: str
    created_at: float
    usage_count: int = 0


@dataclass
class TMMatch:
    source: str
    translation: str
    similarity: float
    entry: TMEntry


class TranslationMemory:
    def __init__(self, tm_path: str = "data/tm") -> None:
        self._tm_path = Path(tm_path)
        self._tm_path.mkdir(parents=True, exist_ok=True)
        self._entries: dict[str, list[TMEntry]] = {}

    def _lang_pair_key(self, source_lang: str, target_lang: str) -> str:
        return f"{source_lang}_{target_lang}"

    def _lang_pair_path(self, key: str) -> Path:
        return self._tm_path / f"{key}.json"

    def _load_pair(self, key: str) -> list[TMEntry]:
        if key in self._entries:
            return self._entries[key]

        path = self._lang_pair_path(key)
        if not path.exists():
            self._entries[key] = []
            return self._entries[key]

        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            entries = [
                TMEntry(
                    source=e["source"],
                    translation=e["translation"],
                    source_lang=e["source_lang"],
                    target_lang=e["target_lang"],
                    created_at=e.get("created_at", 0),
                    usage_count=e.get("usage_count", 0),
                )
                for e in raw
            ]
        except (json.JSONDecodeError, OSError, KeyError):
            entries = []

        self._entries[key] = entries
        return entries

    def _save_pair(self, key: str) -> None:
        entries = self._entries.get(key, [])
        path = self._lang_pair_path(key)
        data = [
            {
                "source": e.source,
                "translation": e.translation,
                "source_lang": e.source_lang,
                "target_lang": e.target_lang,
                "created_at": e.created_at,
                "usage_count": e.usage_count,
            }
            for e in entries
        ]
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def lookup(
        self,
        text: str,
        source_lang: str = "en",
        target_lang: str = "pt-BR",
        threshold: float = 0.8,
        max_results: int = 5,
    ) -> list[TMMatch]:
        key = self._lang_pair_key(source_lang, target_lang)
        entries = self._load_pair(key)
        matches: list[TMMatch] = []

        text_lower = text.lower().strip()

        for entry in entries:
            similarity = SequenceMatcher(None, text_lower, entry.source.lower().strip()).ratio()
            if similarity >= threshold:
                matches.append(TMMatch(
                    source=entry.source,
                    translation=entry.translation,
                    similarity=similarity,
                    entry=entry,
                ))

        matches.sort(key=lambda m: m.similarity, reverse=True)
        return matches[:max_results]

    def store(
        self,
        source_text: str,
        translated_text: str,
        source_lang: str = "en",
        target_lang: str = "pt-BR",
    ) -> None:
        key = self._lang_pair_key(source_lang, target_lang)
        entries = self._load_pair(key)

        for entry in entries:
            if entry.source.strip().lower() == source_text.strip().lower():
                entry.translation = translated_text
                entry.usage_count += 1
                self._save_pair(key)
                return

        entries.append(TMEntry(
            source=source_text,
            translation=translated_text,
            source_lang=source_lang,
            target_lang=target_lang,
            created_at=time.time(),
        ))
        self._save_pair(key)

    def size(self, source_lang: str = "en", target_lang: str = "pt-BR") -> int:
        key = self._lang_pair_key(source_lang, target_lang)
        return len(self._load_pair(key))
