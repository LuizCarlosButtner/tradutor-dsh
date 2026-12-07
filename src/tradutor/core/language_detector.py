from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class LanguageInfo:
    source: str
    target: str
    confidence: float


_WORD_RE = re.compile(r"[a-zA-ZÀ-ÿÀ-ɏ]+")

_LANG_WORDS: dict[str, set[str]] = {
    "en": {
        "the", "is", "are", "was", "were", "have", "has", "been", "will",
        "would", "could", "should", "this", "that", "with", "from", "they",
        "their", "which", "about", "not", "can", "but", "all", "when",
        "your", "there", "each", "than", "into", "other", "these", "then",
    },
    "pt": {
        "de", "da", "do", "que", "em", "para", "com", "uma", "não", "por",
        "mais", "como", "ser", "está", "são", "foi", "seu", "sua", "mas",
        "também", "dos", "das", "nos", "nas", "pelo", "pela", "esse", "essa",
        "este", "esta", "isso", "isto", "quando", "onde", "muito", "pode",
    },
    "es": {
        "el", "la", "los", "las", "del", "una", "por", "con", "para", "que",
        "más", "como", "pero", "ser", "está", "son", "fue", "han", "muy",
        "también", "este", "esta", "ese", "esa", "todo", "puede", "tiene",
        "sobre", "cuando", "donde", "entre", "otro", "otra", "desde", "hasta",
    },
    "fr": {
        "le", "la", "les", "des", "une", "est", "sont", "dans", "pour", "avec",
        "qui", "que", "pas", "sur", "par", "mais", "comme", "tout", "cette",
        "faire", "nous", "vous", "leur", "aussi", "peut", "plus", "être",
        "fait", "aux", "ses", "ont", "dit", "sans", "entre", "sous", "après",
    },
    "de": {
        "der", "die", "das", "und", "ist", "von", "ein", "mit", "auf", "für",
        "den", "dem", "sich", "des", "als", "nicht", "auch", "aus", "aber",
        "nach", "wird", "sind", "hat", "eine", "oder", "wie", "noch", "kann",
        "werden", "über", "bei", "nur", "wenn", "sein", "zum", "zur", "durch",
    },
}

# Unique character patterns that strongly signal a language family
_CHAR_HINTS: dict[str, re.Pattern] = {
    "ja": re.compile(r"[぀-ゟ゠-ヿ]"),
    "zh": re.compile(r"[一-鿿]"),
    "ko": re.compile(r"[가-힯ᄀ-ᇿ]"),
}


class LanguageDetector:
    def detect(self, text: str, target: str = "pt-BR") -> LanguageInfo:
        for lang, pattern in _CHAR_HINTS.items():
            if len(pattern.findall(text)) >= 3:
                return LanguageInfo(source=lang, target=target, confidence=0.9)

        words = [w.lower() for w in _WORD_RE.findall(text)]
        if not words:
            return LanguageInfo(source="auto", target=target, confidence=0.0)

        total = len(words)
        scores: dict[str, float] = {}

        for lang, word_set in _LANG_WORDS.items():
            hits = sum(1 for w in words if w in word_set)
            scores[lang] = hits / total

        best_lang = max(scores, key=scores.get)  # type: ignore[arg-type]
        confidence = min(scores[best_lang] * 2.5, 1.0)

        if confidence < 0.3:
            return LanguageInfo(source="auto", target=target, confidence=confidence)

        return LanguageInfo(source=best_lang, target=target, confidence=confidence)
