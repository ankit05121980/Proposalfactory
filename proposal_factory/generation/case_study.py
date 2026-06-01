"""Enterprise case study generation."""

from __future__ import annotations

import random

from ..models import Artifact, ArtifactType, Diagram, DiagramFormat, Domain, Section
from ..llm import knowledge_base as kb
from .content_engine import ContentEngine
from .diagrams import diagram_factory

CASE_STUDY_DOMAINS = [
    Domain.BANKING, Domain.HEALTHCARE, Domain.GOVERNMENT, Domain.TELECOM,
    Domain.RETAIL, Domain.INSURANCE, Domain.MANUFACTURING, Domain.LOGISTICS,
]

_CLIENT_ARCHETYPES = [
    "a top-tier", "a fast-growing", "a multinational", "a regional", "a market-leading",
    "a publicly-listed", "a private-equity-backed", "a digital-native",
]

_SECTIONS = [
    ("Client Challenge", "case_study_challenge", "business"),
    ("Solution Architecture", "technical_architecture", "application"),
    ("Implementation", "roadmap", None),
    ("Technology Stack", "generic", None),
    ("Business Outcomes & KPIs", "case_study_outcomes", None),
    ("Lessons Learned", "lessons", None),
]


class CaseStudyGenerator:
    def __init__(self, content: ContentEngine | None = None) -> None:
        self.content = content or ContentEngine()

    def generate(self, domain: Domain, index: int = 0, target_pages: int = 18) -> Artifact:
        rng = random.Random(f"{domain.value}-{index}")
        d = kb.domain_data(domain.value)
        driver = rng.choice(d["drivers"])
        archetype = rng.choice(_CLIENT_ARCHETYPES)
        client = f"{archetype} {domain.value.lower()} organization"
        title = f"{domain.value}: {driver.title()} Transformation"
        engagement = f"{driver.title()} Programme"

        artifact = Artifact(
            type=ArtifactType.CASE_STUDY,
            title=title,
            domain=domain,
            subtitle=f"Enterprise case study — {domain.value}",
            target_pages=target_pages,
            tags=[domain.value, "Case Study", driver],
            metadata={"client": client, "engagement": engagement, "index": index},
        )
        per_pages = target_pages / len(_SECTIONS)
        target_words = max(200, self.content.words_for_pages(per_pages))
        for sec_title, kind, diagram_kind in _SECTIONS:
            section = self.content.write_section(
                sec_title,
                kind=kind,
                domain=domain,
                client=client,
                engagement=engagement,
                target_words=target_words,
            )
            if sec_title == "Technology Stack":
                section.body += "\n\n**Reference technology stack:** " + ", ".join(d["stack"]) + "."
            if diagram_kind:
                section.diagrams.append(diagram_factory.build(diagram_kind, DiagramFormat.MERMAID))
            artifact.sections.append(section)
        artifact.summary = (
            f"How {client} addressed {driver} and achieved top-quartile outcomes across "
            f"{', '.join(k[0].lower() for k in d['kpis'][:3])}."
        )
        return artifact

    def generate_batch(self, count: int, target_pages: int = 18) -> list[Artifact]:
        out: list[Artifact] = []
        per_domain = max(1, count // len(CASE_STUDY_DOMAINS))
        idx = 0
        for domain in CASE_STUDY_DOMAINS:
            for i in range(per_domain):
                if idx >= count:
                    break
                out.append(self.generate(domain, index=i, target_pages=target_pages))
                idx += 1
        i = 0
        while idx < count:
            domain = CASE_STUDY_DOMAINS[i % len(CASE_STUDY_DOMAINS)]
            out.append(self.generate(domain, index=per_domain + i, target_pages=target_pages))
            idx += 1
            i += 1
        return out
