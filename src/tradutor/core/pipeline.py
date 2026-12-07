from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from tradutor.core.input_normalizer import InputNormalizer, NormalizedInput
from tradutor.core.language_detector import LanguageDetector, LanguageInfo
from tradutor.core.token_protector import TokenProtector, ProtectedText
from tradutor.core.context_engine import ContextEngine, TranslationContext
from tradutor.core.prompt_builder import PromptBuilder, BuiltPrompt
from tradutor.core.validator import OutputValidator, ValidationResult
from tradutor.core.repair_engine import RepairEngine, RepairResult
from tradutor.core.post_processor import PostProcessor
from tradutor.core.strategy_engine import StrategyEngine
from tradutor.terminology.loader import DictionaryLoader
from tradutor.terminology.matcher import TermMatcher
from tradutor.terminology.resolver import TermResolver, ResolvedGlossary
from tradutor.profiles.loader import ProfileLoader, TranslationProfile
from tradutor.memory.cache import TranslationCache
from tradutor.memory.translation_memory import TranslationMemory
from tradutor.providers.base import TranslationProvider
from tradutor.utils.hashing import compute_hash


@dataclass
class TranslationResult:
    translated: str
    source_lang: str
    target_lang: str
    terms_used: dict = field(default_factory=dict)
    protected_tokens: int = 0
    validation: ValidationResult | None = None
    from_cache: bool = False
    from_tm: bool = False
    metadata: dict = field(default_factory=dict)


class TranslationPipeline:
    def __init__(
        self,
        provider: TranslationProvider,
        config: dict | None = None,
    ) -> None:
        self._provider = provider
        self._config = config or {}

        translation_cfg = self._config.get("translation", {})
        provider_cfg = self._config.get("provider", {})

        self._normalizer = InputNormalizer()
        self._detector = LanguageDetector()
        self._protector = TokenProtector()
        self._context_engine = ContextEngine()
        self._prompt_builder = PromptBuilder()
        self._validator = OutputValidator()
        self._repair_engine = RepairEngine(self._validator)
        self._post_processor = PostProcessor(self._protector)
        self._strategy_engine = StrategyEngine()

        dict_path = translation_cfg.get("terminology", {}).get("dictionaries_path", "dictionaries")
        self._dict_loader = DictionaryLoader(dict_path)
        self._dictionaries = self._dict_loader.load_all()
        self._matcher = TermMatcher(self._dictionaries)
        self._resolver = TermResolver()

        profiles_path = "profiles"
        self._profile_loader = ProfileLoader(profiles_path)

        cache_cfg = translation_cfg.get("cache", {})
        if cache_cfg.get("enabled", True):
            self._cache = TranslationCache(cache_cfg.get("path", "data/cache"))
        else:
            self._cache = None

        mem_cfg = translation_cfg.get("memory", {})
        if mem_cfg.get("enabled", True):
            self._tm = TranslationMemory(mem_cfg.get("path", "data/tm"))
        else:
            self._tm = None

        self._default_target = translation_cfg.get("target_language", "pt-BR")
        self._default_source = translation_cfg.get("source_language", "auto")
        self._validation_enabled = translation_cfg.get("validation", {}).get("enabled", True)
        self._repair_attempts = translation_cfg.get("validation", {}).get("repair_attempts", 2)

    async def translate(
        self,
        text: str,
        target: str | None = None,
        source: str | None = None,
        profile_name: str | None = None,
    ) -> TranslationResult:
        target = target or self._default_target
        source = source or self._default_source

        # 1. Normalize
        normalized = self._normalizer.normalize(text)

        # 2. Detect language
        lang_info = self._detector.detect(normalized.text, target)
        effective_source = source if source != "auto" else lang_info.source

        # 3. Load profile (auto-detect if not specified)
        if profile_name and profile_name != "auto":
            profile = self._profile_loader.load(profile_name)
        else:
            auto_name = self._strategy_engine.detect_profile(normalized)
            profile = self._profile_loader.load(auto_name)

        # 4. Cache lookup
        cache_hash = compute_hash(normalized.text, effective_source, target, profile.name)
        if self._cache:
            cached = self._cache.get(cache_hash)
            if cached:
                return TranslationResult(
                    translated=cached,
                    source_lang=effective_source,
                    target_lang=target,
                    from_cache=True,
                )

        # 5. TM lookup
        if self._tm:
            tm_matches = self._tm.lookup(normalized.text, effective_source, target)
            if tm_matches and tm_matches[0].similarity >= 0.95:
                return TranslationResult(
                    translated=tm_matches[0].translation,
                    source_lang=effective_source,
                    target_lang=target,
                    from_tm=True,
                )

        # 6. Terminology
        matches = self._matcher.find_matches(normalized.text)
        glossary = self._resolver.resolve(matches)

        # 7. Token protection
        protected = self._protector.protect(normalized.text)

        # 8. Context
        context = self._context_engine.build_context(
            normalized.text, normalized.text, normalized.format
        )
        context_str = ""
        if context.section_title:
            context_str += f"Section: {context.section_title}\n"
        if context.domain_hints:
            context_str += f"Domain: {', '.join(context.domain_hints)}\n"

        # 9. Build prompt
        built = self._prompt_builder.build(
            text=protected.text,
            source_language=effective_source,
            target_language=target,
            strategy=profile.strategy,
            glossary=glossary.terms or None,
            locked_terms=glossary.locked or None,
            context=context_str,
            additional_instructions=profile.additional_instructions,
        )

        # 10. Call provider
        raw_translation = await self._provider.translate(
            prompt=built.user_prompt,
            system_prompt=built.system_prompt,
        )

        # 11. Validate
        validation = None
        if self._validation_enabled:
            validation = self._validator.validate(
                original=normalized.text,
                translated=raw_translation,
                target_lang=target,
                token_map=protected.token_map,
                glossary=glossary.terms,
                original_format=normalized.format,
            )

            # 12. Repair if needed
            if not validation.passed:
                repair = self._repair_engine.repair(
                    translated=raw_translation,
                    original=normalized.text,
                    validation=validation,
                    token_map=protected.token_map,
                    max_attempts=self._repair_attempts,
                    target_lang=target,
                    glossary=glossary.terms,
                    original_format=normalized.format,
                )
                raw_translation = repair.text
                validation = repair.final_validation

        # 13. Post-process
        final_text = self._post_processor.process(
            text=raw_translation,
            token_map=protected.token_map,
        )

        # 14. Store in cache and TM
        if self._cache:
            self._cache.set(cache_hash, normalized.text, final_text, effective_source, target, profile.name)

        if self._tm:
            self._tm.store(normalized.text, final_text, effective_source, target)

        return TranslationResult(
            translated=final_text,
            source_lang=effective_source,
            target_lang=target,
            terms_used=glossary.terms,
            protected_tokens=len(protected.token_map),
            validation=validation,
            metadata={
                "format": normalized.format,
                "profile": profile.name,
                "strategy": profile.strategy,
                "domains": context.domain_hints,
            },
        )
