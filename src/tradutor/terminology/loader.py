from __future__ import annotations

import json
from pathlib import Path

LAYER_ORDER = ("system", "technical", "project", "user")


class DictionaryLoader:
    def __init__(self, dictionaries_path: str = "dictionaries"):
        self._dir = Path(dictionaries_path)

    def load_all(self) -> dict[str, dict]:
        return {name: self.load_single(name) for name in LAYER_ORDER}

    def load_single(self, name: str) -> dict:
        path = self._dir / f"{name}.json"
        if not path.exists():
            return {}
        with open(path, encoding="utf-8") as f:
            return json.load(f)
