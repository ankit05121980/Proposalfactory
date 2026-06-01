"""Reusable knowledge article generation."""

from __future__ import annotations

from ..models import Artifact, ArtifactType, Domain, Section
from ..llm import knowledge_base as kb
from .content_engine import ContentEngine

_SUBSECTIONS = [
    ("Overview", "knowledge_article"),
    ("Reference Architecture", "technical_architecture"),
    ("Implementation Guidance", "solution_approach"),
    ("Operating Model & Governance", "support_model"),
    ("Anti-Patterns & Pitfalls", "generic"),
    ("Metrics & Benchmarks", "generic"),
]


class KnowledgeGenerator:
    def __init__(self, content: ContentEngine | None = None) -> None:
        self.content = content or ContentEngine()

    def topics(self) -> list[tuple[str, str]]:
        """Return (category, topic) pairs for the whole knowledge base."""

        out: list[tuple[str, str]] = []
        for category, items in kb.KNOWLEDGE_TOPICS.items():
            for t in items:
                out.append((category, t))
        return out

    def generate(self, category: str, topic: str, target_pages: int = 14) -> Artifact:
        artifact = Artifact(
            type=ArtifactType.KNOWLEDGE_ARTICLE,
            title=topic,
            domain=Domain.GENERAL,
            subtitle=f"Knowledge article — {category}",
            target_pages=target_pages,
            tags=[category, "Knowledge", topic],
            metadata={"category": category, "topic": topic},
        )
        per_pages = target_pages / len(_SUBSECTIONS)
        target_words = max(200, self.content.words_for_pages(per_pages))
        for sec_title, kind in _SUBSECTIONS:
            section = self.content.write_section(
                sec_title,
                kind=kind,
                topic=topic,
                target_words=target_words,
            )
            artifact.sections.append(section)
        artifact.summary = f"A practitioner reference for {topic} ({category})."
        return artifact

    def generate_batch(self, count: int, target_pages: int = 14) -> list[Artifact]:
        topics = self.topics()
        out: list[Artifact] = []
        i = 0
        while len(out) < count:
            category, topic = topics[i % len(topics)]
            suffix = f" (Vol. {i // len(topics) + 1})" if i >= len(topics) else ""
            art = self.generate(category, topic + suffix, target_pages=target_pages)
            out.append(art)
            i += 1
        return out
