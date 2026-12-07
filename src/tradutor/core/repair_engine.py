from __future__ import annotations

import re
from dataclasses import dataclass, field

from tradutor.core.validator import OutputValidator, ValidationResult


@dataclass
class RepairResult:
    text: str
    repairs_applied: list[str] = field(default_factory=list)
    final_validation: ValidationResult | None = None


class RepairEngine:
    def __init__(self, validator: OutputValidator | None = None) -> None:
        self._validator = validator or OutputValidator()

    def repair(
        self,
        translated: str,
        original: str,
        validation: ValidationResult,
        token_map: dict[str, dict] | None = None,
        max_attempts: int = 2,
        **validate_kwargs,
    ) -> RepairResult:
        text = translated
        all_repairs: list[str] = []

        for attempt in range(max_attempts):
            if validation.passed:
                break

            for failure in validation.failures:
                if failure.severity != "error":
                    continue

                repaired, repair_desc = self._apply_fix(text, failure, original, token_map or {})
                if repaired != text:
                    text = repaired
                    all_repairs.append(f"[attempt {attempt + 1}] {repair_desc}")

            validation = self._validator.validate(
                original=original,
                translated=text,
                token_map=token_map,
                **validate_kwargs,
            )

        return RepairResult(
            text=text,
            repairs_applied=all_repairs,
            final_validation=validation,
        )

    def _apply_fix(
        self,
        text: str,
        failure: "ValidationFailure",
        original: str,
        token_map: dict[str, dict],
    ) -> tuple[str, str]:
        if failure.check == "tokens":
            return self._fix_missing_token(text, failure, token_map)
        if failure.check == "urls":
            return self._fix_missing_url(text, failure, original)
        if failure.check == "placeholders":
            return self._fix_missing_placeholder(text, failure, original)
        if failure.check == "code_blocks":
            return self._fix_code_blocks(text, failure, original)
        return text, ""

    def _fix_missing_token(
        self, text: str, failure: "ValidationFailure", token_map: dict[str, dict]
    ) -> tuple[str, str]:
        marker = failure.details.get("marker", "")
        original_value = failure.details.get("original", "")
        if not marker or not original_value:
            return text, ""

        # The model may have translated the token content instead of keeping the marker
        if original_value in text:
            text = text.replace(original_value, marker, 1)
            return text, f"Restored token marker {marker} (model used original value)"

        return text, ""

    def _fix_missing_url(
        self, text: str, failure: "ValidationFailure", original: str
    ) -> tuple[str, str]:
        url = failure.details.get("url", "")
        if not url:
            return text, ""

        # Append missing URL at the end as a fallback
        if url not in text:
            text = text.rstrip() + f"\n{url}"
            return text, f"Appended missing URL: {url}"

        return text, ""

    def _fix_missing_placeholder(
        self, text: str, failure: "ValidationFailure", original: str
    ) -> tuple[str, str]:
        placeholder = failure.details.get("placeholder", "")
        if not placeholder:
            return text, ""

        # Try to find a translated version and replace it
        # e.g., {{USER_NAME}} might have become {{NOME_USUARIO}}
        ph_re = re.compile(r'\{\{[\w.]+\}\}|\$\{[\w.]+\}|\{[\d]+\}')
        original_phs = set(ph_re.findall(original))
        translated_phs = set(ph_re.findall(text))

        extra_in_translated = translated_phs - original_phs
        if extra_in_translated:
            for extra in extra_in_translated:
                text = text.replace(extra, placeholder, 1)
                return text, f"Replaced translated placeholder {extra} with {placeholder}"

        return text, ""

    def _fix_code_blocks(
        self, text: str, failure: "ValidationFailure", original: str
    ) -> tuple[str, str]:
        original_count = failure.details.get("original_count", 0)
        translated_count = failure.details.get("translated_count", 0)

        if translated_count < original_count:
            missing = original_count - translated_count
            text = text + "\n```" * missing
            return text, f"Added {missing} missing code block fence(s)"

        return text, ""
