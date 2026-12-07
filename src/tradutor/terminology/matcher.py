from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class TermMatch:
    term: str
    position: tuple[int, int]
    entry: dict
    source_dict: str


PRIORITY_ORDER = ("user", "project", "technical", "system")


class TermMatcher:
    def __init__(self, dictionaries: dict[str, dict]):
        self._dictionaries = dictionaries

    def find_matches(self, text: str) -> list[TermMatch]:
        matches: list[TermMatch] = []
        seen_positions: set[tuple[int, int]] = set()
        text_lower = text.lower()

        for dict_name in PRIORITY_ORDER:
            entries = self._dictionaries.get(dict_name, {})
            for term_key, entry in entries.items():
                needles = [term_key]
                needles.extend(entry.get("aliases", []))
                for needle in needles:
                    pattern = re.compile(re.escape(needle), re.IGNORECASE)
                    for m in pattern.finditer(text):
                        pos = (m.start(), m.end())
                        if any(self._overlaps(pos, s) for s in seen_positions):
                            continue
                        seen_positions.add(pos)
                        matches.append(
                            TermMatch(
                                term=term_key,
                                position=pos,
                                entry=entry,
                                source_dict=dict_name,
                            )
                        )

        matches.sort(key=lambda m: m.position[0])
        return matches

    @staticmethod
    def _overlaps(a: tuple[int, int], b: tuple[int, int]) -> bool:
        return a[0] < b[1] and b[0] < a[1]
