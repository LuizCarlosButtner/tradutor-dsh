from __future__ import annotations

from dataclasses import dataclass, field

from tradutor.terminology.matcher import TermMatch, PRIORITY_ORDER


@dataclass
class ResolvedGlossary:
    terms: dict[str, str] = field(default_factory=dict)
    locked: list[str] = field(default_factory=list)
    contextual: list[dict] = field(default_factory=list)


PRIORITY_RANK = {name: i for i, name in enumerate(PRIORITY_ORDER)}


class TermResolver:
    def resolve(self, matches: list[TermMatch]) -> ResolvedGlossary:
        best: dict[str, TermMatch] = {}
        for match in matches:
            existing = best.get(match.term)
            if existing is None or PRIORITY_RANK.get(match.source_dict, 99) < PRIORITY_RANK.get(
                existing.source_dict, 99
            ):
                best[match.term] = match

        glossary = ResolvedGlossary()
        for term, match in best.items():
            entry = match.entry
            if entry.get("locked", False):
                glossary.locked.append(term)
            else:
                glossary.terms[term] = entry.get("translation", term)

            if entry.get("context") and len(entry["context"]) > 1:
                glossary.contextual.append(
                    {"term": term, "translation": entry.get("translation", term), "context": entry["context"]}
                )

        return glossary
