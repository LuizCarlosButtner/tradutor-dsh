from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class TranslationContext:
    section_title: str | None
    surrounding: str
    doc_type: str
    domain_hints: list[str] = field(default_factory=list)


class ContextEngine:
    def __init__(self) -> None:
        self._heading_re = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)
        self._domain_keywords: dict[str, list[str]] = {
            "web": ["browser", "DOM", "CSS", "HTML", "JavaScript", "React", "Vue", "Angular",
                    "frontend", "backend", "API", "REST", "GraphQL", "HTTP", "URL", "cookie",
                    "session", "navegador", "página"],
            "devops": ["deploy", "CI/CD", "pipeline", "Docker", "Kubernetes", "container",
                       "cluster", "pod", "node", "AWS", "Azure", "GCP", "terraform",
                       "ansible", "jenkins", "github actions"],
            "database": ["SQL", "query", "table", "index", "migration", "schema", "PostgreSQL",
                         "MySQL", "MongoDB", "Redis", "transaction", "record", "field",
                         "primary key", "foreign key"],
            "security": ["authentication", "authorization", "encryption", "token", "OAuth",
                         "JWT", "SSL", "TLS", "certificate", "firewall", "CORS", "XSS",
                         "CSRF", "injection"],
            "mobile": ["iOS", "Android", "Swift", "Kotlin", "React Native", "Flutter",
                       "app", "mobile", "touch", "gesture", "notification"],
            "data_science": ["model", "training", "dataset", "feature", "prediction",
                             "accuracy", "neural", "deep learning", "machine learning",
                             "tensor", "epoch", "batch"],
        }

    def build_context(
        self,
        full_text: str,
        segment: str,
        doc_type: str = "plain",
    ) -> TranslationContext:
        section_title = self._find_section_title(full_text, segment)
        surrounding = self._get_surrounding(full_text, segment)
        domain_hints = self._detect_domains(full_text)

        return TranslationContext(
            section_title=section_title,
            surrounding=surrounding,
            doc_type=doc_type,
            domain_hints=domain_hints,
        )

    def _find_section_title(self, full_text: str, segment: str) -> str | None:
        seg_pos = full_text.find(segment)
        if seg_pos == -1:
            return None

        headings = list(self._heading_re.finditer(full_text))
        current_heading = None
        for match in headings:
            if match.start() <= seg_pos:
                current_heading = match.group(2).strip()
            else:
                break
        return current_heading

    def _get_surrounding(self, full_text: str, segment: str, max_chars: int = 500) -> str:
        seg_pos = full_text.find(segment)
        if seg_pos == -1:
            return ""

        before_start = max(0, seg_pos - max_chars)
        after_end = min(len(full_text), seg_pos + len(segment) + max_chars)

        before = full_text[before_start:seg_pos].strip()
        after = full_text[seg_pos + len(segment):after_end].strip()

        parts = []
        if before:
            parts.append(before)
        if after:
            parts.append(after)
        return "\n---\n".join(parts)

    def _detect_domains(self, text: str) -> list[str]:
        text_lower = text.lower()
        domain_scores: dict[str, int] = {}

        for domain, keywords in self._domain_keywords.items():
            score = sum(1 for kw in keywords if kw.lower() in text_lower)
            if score >= 2:
                domain_scores[domain] = score

        return sorted(domain_scores, key=domain_scores.get, reverse=True)[:3]
