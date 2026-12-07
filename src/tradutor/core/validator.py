from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class ValidationFailure:
    check: str
    severity: str  # "error" | "warning"
    message: str
    details: dict = field(default_factory=dict)


@dataclass
class ValidationResult:
    passed: bool
    failures: list[ValidationFailure] = field(default_factory=list)
    score: float = 1.0


class OutputValidator:
    def validate(
        self,
        original: str,
        translated: str,
        target_lang: str = "pt-BR",
        token_map: dict[str, dict] | None = None,
        glossary: dict[str, str] | None = None,
        original_format: str = "plain",
    ) -> ValidationResult:
        failures: list[ValidationFailure] = []

        failures.extend(self._check_tokens(translated, token_map or {}))
        failures.extend(self._check_code_blocks(original, translated))
        failures.extend(self._check_urls(original, translated))
        failures.extend(self._check_placeholders(original, translated))
        failures.extend(self._check_terminology(translated, glossary or {}))
        failures.extend(self._check_length_ratio(original, translated))
        failures.extend(self._check_empty(translated))

        if original_format == "json":
            failures.extend(self._check_json_valid(translated))

        error_count = sum(1 for f in failures if f.severity == "error")
        warning_count = sum(1 for f in failures if f.severity == "warning")

        score = max(0.0, 1.0 - (error_count * 0.2) - (warning_count * 0.05))

        return ValidationResult(
            passed=error_count == 0,
            failures=failures,
            score=score,
        )

    def _check_tokens(self, translated: str, token_map: dict[str, dict]) -> list[ValidationFailure]:
        failures = []
        for marker in token_map:
            if marker not in translated:
                failures.append(ValidationFailure(
                    check="tokens",
                    severity="error",
                    message=f"Protected token {marker} missing from translation",
                    details={"marker": marker, "original": token_map[marker].get("original", "")},
                ))
        return failures

    def _check_code_blocks(self, original: str, translated: str) -> list[ValidationFailure]:
        original_count = original.count("```")
        translated_count = translated.count("```")
        if original_count != translated_count:
            return [ValidationFailure(
                check="code_blocks",
                severity="error",
                message=f"Code block fence count mismatch: {original_count} vs {translated_count}",
                details={"original_count": original_count, "translated_count": translated_count},
            )]
        return []

    def _check_urls(self, original: str, translated: str) -> list[ValidationFailure]:
        url_re = re.compile(r'https?://[^\s\])<>"\']+')
        original_urls = set(url_re.findall(original))
        translated_urls = set(url_re.findall(translated))
        missing = original_urls - translated_urls
        failures = []
        for url in missing:
            failures.append(ValidationFailure(
                check="urls",
                severity="error",
                message=f"URL missing from translation: {url}",
                details={"url": url},
            ))
        return failures

    def _check_placeholders(self, original: str, translated: str) -> list[ValidationFailure]:
        placeholder_re = re.compile(r'\{\{[\w.]+\}\}|\$\{[\w.]+\}|\{[\d]+\}')
        original_ph = set(placeholder_re.findall(original))
        translated_ph = set(placeholder_re.findall(translated))
        missing = original_ph - translated_ph
        failures = []
        for ph in missing:
            failures.append(ValidationFailure(
                check="placeholders",
                severity="error",
                message=f"Placeholder missing from translation: {ph}",
                details={"placeholder": ph},
            ))
        return failures

    def _check_terminology(self, translated: str, glossary: dict[str, str]) -> list[ValidationFailure]:
        failures = []
        translated_lower = translated.lower()
        for term, expected_translation in glossary.items():
            if expected_translation.lower() not in translated_lower:
                failures.append(ValidationFailure(
                    check="terminology",
                    severity="warning",
                    message=f"Expected term '{expected_translation}' (for '{term}') not found in translation",
                    details={"term": term, "expected": expected_translation},
                ))
        return failures

    def _check_length_ratio(self, original: str, translated: str) -> list[ValidationFailure]:
        if not original.strip():
            return []
        ratio = len(translated) / len(original)
        if ratio < 0.3 or ratio > 3.0:
            return [ValidationFailure(
                check="length_ratio",
                severity="warning",
                message=f"Suspicious length ratio: {ratio:.2f} (original={len(original)}, translated={len(translated)})",
                details={"ratio": ratio},
            )]
        return []

    def _check_empty(self, translated: str) -> list[ValidationFailure]:
        if not translated.strip():
            return [ValidationFailure(
                check="empty",
                severity="error",
                message="Translation is empty",
            )]
        return []

    def _check_json_valid(self, translated: str) -> list[ValidationFailure]:
        import json
        try:
            json.loads(translated)
        except json.JSONDecodeError as e:
            return [ValidationFailure(
                check="json_valid",
                severity="error",
                message=f"Translation is not valid JSON: {e}",
                details={"error": str(e)},
            )]
        return []
