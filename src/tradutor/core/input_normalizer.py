from __future__ import annotations

import json
import re
from dataclasses import dataclass, field


@dataclass
class NormalizedInput:
    text: str
    format: str
    metadata: dict = field(default_factory=dict)
    original: str = ""


class InputNormalizer:
    _FRONTMATTER_RE = re.compile(r"\A---\n(.*?\n)---\n", re.DOTALL)
    _HEADING_RE = re.compile(r"^#{1,6}\s", re.MULTILINE)
    _MD_LINK_RE = re.compile(r"\[.+?\]\(.+?\)")
    _CODE_FENCE_RE = re.compile(r"^```", re.MULTILINE)
    _HTML_TAG_RE = re.compile(r"<(?:div|span|p|a|h[1-6]|ul|ol|li|table|img|br|hr)\b", re.IGNORECASE)
    _CODE_KEYWORDS = re.compile(
        r"^(?:def |class |function |import |from |var |const |let |public |private |package )",
        re.MULTILINE,
    )

    def normalize(self, text: str) -> NormalizedInput:
        original = text

        text = text.lstrip("﻿")
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = "\n".join(line.rstrip() for line in text.split("\n"))
        text = text.strip("\n") + "\n"

        metadata: dict = {}
        content_for_detect = text

        fm = self._FRONTMATTER_RE.match(text)
        if fm:
            try:
                import yaml
                metadata = yaml.safe_load(fm.group(1)) or {}
            except Exception:
                metadata = {"_raw_frontmatter": fm.group(1)}
            content_for_detect = text[fm.end():]

        fmt = self._detect_format(content_for_detect)

        return NormalizedInput(text=text, format=fmt, metadata=metadata, original=original)

    def _detect_format(self, text: str) -> str:
        stripped = text.strip()
        if not stripped:
            return "plain"

        try:
            json.loads(stripped)
            return "json"
        except (json.JSONDecodeError, ValueError):
            pass

        # YAML: key-value lines without markdown indicators
        if re.match(r"^[a-zA-Z_][\w]*:\s", stripped) and not self._HEADING_RE.search(stripped):
            return "yaml"

        md_signals = sum([
            bool(self._HEADING_RE.search(text)),
            bool(self._MD_LINK_RE.search(text)),
            bool(self._CODE_FENCE_RE.search(text)),
        ])
        if md_signals >= 2:
            return "markdown"
        if self._HEADING_RE.search(text) and len(text.splitlines()) > 1:
            return "markdown"

        if self._HTML_TAG_RE.search(text):
            return "html"

        code_matches = len(self._CODE_KEYWORDS.findall(text))
        if code_matches >= 2:
            return "code"

        if md_signals >= 1:
            return "markdown"

        return "plain"
