from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path


@dataclass
class CacheEntry:
    hash: str
    input: str
    output: str
    source: str
    target: str
    profile: str
    created_at: float
    hits: int = 0


class TranslationCache:
    def __init__(self, cache_path: str = "data/cache", ttl_days: int = 30) -> None:
        self._cache_path = Path(cache_path)
        self._cache_path.mkdir(parents=True, exist_ok=True)
        self._ttl_seconds = ttl_days * 86400

    def get(self, cache_hash: str) -> str | None:
        path = self._entry_path(cache_hash)
        if not path.exists():
            return None

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None

        if time.time() - data.get("created_at", 0) > self._ttl_seconds:
            path.unlink(missing_ok=True)
            return None

        data["hits"] = data.get("hits", 0) + 1
        try:
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass

        return data.get("output")

    def set(
        self,
        cache_hash: str,
        input_text: str,
        output_text: str,
        source: str,
        target: str,
        profile: str = "",
    ) -> None:
        entry = CacheEntry(
            hash=cache_hash,
            input=input_text,
            output=output_text,
            source=source,
            target=target,
            profile=profile,
            created_at=time.time(),
        )
        path = self._entry_path(cache_hash)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(asdict(entry), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def invalidate(self, cache_hash: str) -> bool:
        path = self._entry_path(cache_hash)
        if path.exists():
            path.unlink()
            return True
        return False

    def clear(self) -> int:
        count = 0
        for f in self._cache_path.rglob("*.json"):
            f.unlink()
            count += 1
        return count

    def _entry_path(self, cache_hash: str) -> Path:
        return self._cache_path / cache_hash[:2] / f"{cache_hash}.json"
