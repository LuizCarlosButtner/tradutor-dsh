from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class BuiltPrompt:
    system_prompt: str
    user_prompt: str


STRATEGY_INSTRUCTIONS: dict[str, str] = {
    "technical": (
        "You are a professional technical translator. "
        "Prioritize precision and consistency over natural flow. "
        "Keep acronyms, abbreviations, and technical jargon unchanged unless the glossary specifies otherwise."
    ),
    "documentation": (
        "You are a professional documentation translator. "
        "Preserve all formatting, structure, headings, links, and code examples exactly as they appear. "
        "Translate only the prose content."
    ),
    "conversational": (
        "You are a professional translator specializing in conversational content. "
        "Prioritize natural, fluent language that sounds native to the target audience."
    ),
    "code": (
        "You are a professional translator for source code files. "
        "Only translate comments and user-facing string literals. "
        "Never modify code logic, variable names, function names, or any programmatic constructs."
    ),
    "literal": (
        "You are a professional literal translator. "
        "Translate as closely to the original as possible while maintaining grammatical correctness."
    ),
    "natural": (
        "You are a professional translator. "
        "Produce a natural, fluent translation that reads as if it were originally written in the target language."
    ),
    "marketing": (
        "You are a professional marketing translator. "
        "Adapt the message culturally for the target audience. "
        "Prioritize emotional impact and persuasiveness over literal accuracy."
    ),
}


class PromptBuilder:
    def build(
        self,
        text: str,
        source_language: str,
        target_language: str,
        strategy: str = "technical",
        glossary: dict[str, str] | None = None,
        locked_terms: list[str] | None = None,
        context: str = "",
        additional_instructions: str = "",
    ) -> BuiltPrompt:
        system_prompt = self._build_system_prompt(
            source_language=source_language,
            target_language=target_language,
            strategy=strategy,
            glossary=glossary,
            locked_terms=locked_terms,
            context=context,
            additional_instructions=additional_instructions,
        )
        user_prompt = text
        return BuiltPrompt(system_prompt=system_prompt, user_prompt=user_prompt)

    def _build_system_prompt(
        self,
        source_language: str,
        target_language: str,
        strategy: str,
        glossary: dict[str, str] | None,
        locked_terms: list[str] | None,
        context: str,
        additional_instructions: str,
    ) -> str:
        parts: list[str] = []

        role = STRATEGY_INSTRUCTIONS.get(strategy, STRATEGY_INSTRUCTIONS["technical"])
        parts.append(role)

        parts.append(
            f"\nTranslate from {source_language} to {target_language}."
        )

        parts.append(
            "\nRules:\n"
            "1. Preserve the original meaning exactly.\n"
            "2. Do not add information that is not in the original.\n"
            "3. Do not remove any information from the original.\n"
            "4. Preserve all Markdown formatting and structure.\n"
            "5. Preserve all code blocks and inline code unchanged.\n"
            "6. Preserve all URLs, file paths, and email addresses unchanged.\n"
            "7. Preserve all protected tokens (⟦TKN_XXX⟧) exactly as they appear.\n"
            "8. Follow the terminology glossary strictly.\n"
            "9. Maintain technical consistency throughout.\n"
            "10. Return ONLY the translated content, nothing else."
        )

        if glossary:
            glossary_lines = [f"  {term} → {translation}" for term, translation in glossary.items()]
            parts.append("\nTerminology glossary (use these exact translations):\n" + "\n".join(glossary_lines))

        if locked_terms:
            parts.append(
                "\nDo NOT translate these terms — keep them exactly as they appear:\n  "
                + ", ".join(locked_terms)
            )

        if context:
            parts.append(f"\nContext for disambiguation:\n{context}")

        if additional_instructions:
            parts.append(f"\nAdditional instructions:\n{additional_instructions}")

        return "\n".join(parts)
