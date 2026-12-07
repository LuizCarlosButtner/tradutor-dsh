from __future__ import annotations

import re

from tradutor.core.token_protector import TokenProtector


class PostProcessor:
    _ARTIFACT_PATTERNS = [
        re.compile(r"^(?:Here is|Here's|Aqui está|Segue)\s+(?:the|a|o)\s+translat\w*[:\s]*\n*", re.IGNORECASE),
        re.compile(r"^(?:Translation|Tradução|Resultado)[:\s]*\n*", re.IGNORECASE),
        re.compile(r"^\s*---\s*\n", re.MULTILINE),
    ]

    def __init__(self, token_protector: TokenProtector | None = None) -> None:
        self._token_protector = token_protector or TokenProtector()

    def process(
        self,
        text: str,
        token_map: dict[str, dict] | None = None,
    ) -> str:
        if token_map:
            text = self._token_protector.restore(text, token_map)

        text = self._remove_artifacts(text)
        text = self._normalize_whitespace(text)
        text = self._ensure_trailing_newline(text)

        return text

    def _remove_artifacts(self, text: str) -> str:
        for pattern in self._ARTIFACT_PATTERNS:
            text = pattern.sub("", text, count=1)
        return text

    def _normalize_whitespace(self, text: str) -> str:
        lines = text.split("\n")
        cleaned = []
        for line in lines:
            line = line.rstrip()
            line = re.sub(r"[ \t]{2,}", " ", line)
            cleaned.append(line)

        text = "\n".join(cleaned)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text

    def _ensure_trailing_newline(self, text: str) -> str:
        if text and not text.endswith("\n"):
            text += "\n"
        return text
