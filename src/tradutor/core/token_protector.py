from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class ProtectedText:
    text: str
    token_map: dict[str, dict] = field(default_factory=dict)


_PROTECTION_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("code_block", re.compile(r"```[\s\S]*?```")),
    ("inline_code", re.compile(r"`[^`\n]+`")),
    ("url", re.compile(r"https?://[^\s\])<>\"']+")),
    ("file_path", re.compile(r"(?:\.{0,2}/[\w./-]+|[A-Z]:\\[\w.\\/-]+)")),
    ("placeholder", re.compile(r"\{\{[\w.]+\}\}|\$\{[\w.]+\}|\{\d+\}|%[sd]|%\([\w]+\)[sd]")),
    ("env_var", re.compile(r"(?:process\.env\.\w+|\$[A-Z_]\w*|os\.environ\[['\"]?\w+['\"]?\])")),
    ("html_tag", re.compile(r"</?[\w][\w-]*(?:\s[^>]*)?\s*/?>")),
    ("email", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
]

_MARKER_PATTERN = re.compile(r"⟦TKN_\d{3}⟧")


def _ranges_overlap(start: int, end: int, claimed: list[tuple[int, int]]) -> bool:
    for cs, ce in claimed:
        if start < ce and end > cs:
            return True
    return False


class TokenProtector:
    def protect(self, text: str) -> ProtectedText:
        claimed: list[tuple[int, int]] = []
        replacements: list[tuple[int, int, str, str, str]] = []
        counter = 0

        for token_type, pattern in _PROTECTION_RULES:
            for m in pattern.finditer(text):
                start, end = m.start(), m.end()
                if _ranges_overlap(start, end, claimed):
                    continue
                counter += 1
                marker = f"⟦TKN_{counter:03d}⟧"
                replacements.append((start, end, marker, m.group(), token_type))
                claimed.append((start, end))

        replacements.sort(key=lambda r: r[0], reverse=True)

        token_map: dict[str, dict] = {}
        result = text
        for start, end, marker, original, token_type in replacements:
            result = result[:start] + marker + result[end:]
            token_map[marker] = {"original": original, "type": token_type}

        return ProtectedText(text=result, token_map=token_map)

    def restore(self, text: str, token_map: dict[str, dict]) -> str:
        for marker, entry in token_map.items():
            text = text.replace(marker, entry["original"])
        return text

    def validate_restoration(self, text: str, token_map: dict[str, dict]) -> list[str]:
        return _MARKER_PATTERN.findall(text)
