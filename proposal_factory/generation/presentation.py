"""Presentation factory.

Builds executive, architecture, proposal and discovery-workshop decks with
editable diagrams, infographic-style bullet content and speaker notes.
"""

from __future__ import annotations

import re

from ..models import (
    Artifact,
    ArtifactType,
    DiagramFormat,
    Domain,
    Presentation,
    Slide,
)
from ..llm import knowledge_base as kb
from .content_engine import ContentEngine
from .diagrams import diagram_factory

DECK_TYPES = {
    "executive": "Executive Presentation",
    "architecture": "Architecture Deck",
    "proposal": "Proposal Presentation",
    "discovery": "Discovery Workshop Deck",
}


class PresentationGenerator:
    def __init__(self, content: ContentEngine | None = None) -> None:
        self.content = content or ContentEngine()

    def generate(
        self,
        deck_type: str = "executive",
        *,
        title: str | None = None,
        domain: Domain = Domain.GENERAL,
        client: str = "the client",
        engagement: str = "the engagement",
        slide_count: int = 28,
    ) -> Presentation:
        d = kb.domain_data(domain.value)
        title = title or f"{engagement} — {DECK_TYPES.get(deck_type, 'Presentation')}"
        pres = Presentation(title=title, subtitle=f"Prepared for {client}")

        # Title slide
        pres.slides.append(
            Slide(
                title=title,
                bullets=[f"Prepared for {client}", f"Domain: {domain.value}", DECK_TYPES.get(deck_type, "")],
                speaker_notes="Welcome the audience, set context and outline the agenda.",
            )
        )

        agenda = self._agenda_for(deck_type)
        pres.slides.append(
            Slide(title="Agenda", bullets=agenda, speaker_notes="Walk through the agenda at a high level.")
        )

        for topic in agenda:
            pres.slides.append(self._content_slide(topic, domain, client, engagement, d))

        # Architecture slide with editable diagram
        pres.slides.append(
            Slide(
                title="Reference Architecture",
                bullets=[
                    "Cloud-native, event-driven microservices",
                    "Unified data platform powering analytics & AI",
                    "Zero-trust security embedded by design",
                ],
                speaker_notes="Use the diagram to walk through the target architecture layer by layer.",
                diagram=diagram_factory.build("application", DiagramFormat.MERMAID, "Reference Architecture"),
            )
        )

        # KPI / outcomes slide
        pres.slides.append(
            Slide(
                title="Target Outcomes",
                bullets=[f"{k[0]}: {k[1]} → {k[2]}" for k in d["kpis"]],
                speaker_notes="Anchor the discussion in measurable business outcomes.",
            )
        )

        # Pad / trim to requested slide count
        i = 0
        extra_topics = self._extra_topics(deck_type)
        while len(pres.slides) < slide_count:
            topic = extra_topics[i % len(extra_topics)]
            pres.slides.append(self._content_slide(topic, domain, client, engagement, d))
            i += 1
        pres.slides = pres.slides[: max(slide_count, 6)]

        # Closing slide
        pres.slides.append(
            Slide(
                title="Next Steps",
                bullets=["Confirm scope and mobilize", "Establish delivery platform", "Validate thin slice", "Scale delivery"],
                speaker_notes="Drive to a clear, time-bound set of next actions.",
            )
        )
        return pres

    # ------------------------------------------------------------------
    def _agenda_for(self, deck_type: str) -> list[str]:
        base = {
            "executive": ["Context & Drivers", "Vision", "Approach", "Value Case", "Roadmap"],
            "architecture": ["Context", "Principles", "Application Architecture", "Data Architecture", "Security"],
            "proposal": ["Understanding", "Solution", "Delivery Model", "Commercials", "Why Us"],
            "discovery": ["Objectives", "Current State", "Pain Points", "Opportunities", "Workshop Plan"],
        }
        return base.get(deck_type, base["executive"])

    def _extra_topics(self, deck_type: str) -> list[str]:
        return [
            "Operating Model", "Delivery Methodology", "Risk Management", "Change Management",
            "Cloud Strategy", "Data Strategy", "AI Strategy", "Compliance Posture",
            "Migration Approach", "Support Model", "Team & Governance", "Investment Phasing",
        ]

    def _content_slide(self, topic, domain, client, engagement, d) -> Slide:
        # Use the content engine to produce 3-5 crisp bullets + notes.
        kind_map = {
            "Cloud Strategy": "cloud_architecture",
            "Data Strategy": "data_architecture",
            "AI Strategy": "generic",
            "Risk Management": "risk_register",
            "Approach": "solution_approach",
            "Solution": "solution_approach",
            "Roadmap": "roadmap",
        }
        section = self.content.write_section(
            topic,
            kind=kind_map.get(topic, "generic"),
            domain=domain,
            client=client,
            engagement=engagement,
            target_words=120,
        )
        bullets = self._to_bullets(section.body)
        return Slide(
            title=topic,
            bullets=bullets,
            speaker_notes=self._first_sentences(section.body, 3),
        )

    def _to_bullets(self, body: str, max_bullets: int = 5) -> list[str]:
        bullets: list[str] = []
        for line in body.splitlines():
            line = line.strip()
            if line.startswith(("-", "*")):
                bullets.append(line.lstrip("-* ").strip())
        if not bullets:
            sentences = re.split(r"(?<=[.!?])\s+", re.sub(r"[#*|]", "", body))
            bullets = [s.strip() for s in sentences if 20 < len(s.strip()) < 160]
        return bullets[:max_bullets] or ["Key point to be elaborated by the presenter."]

    def _first_sentences(self, body: str, n: int) -> str:
        text = re.sub(r"[#*|]", "", body)
        sentences = re.split(r"(?<=[.!?])\s+", text)
        return " ".join(s.strip() for s in sentences[:n] if s.strip())

    def as_artifact(self, pres: Presentation, domain: Domain = Domain.GENERAL) -> Artifact:
        return Artifact(
            type=ArtifactType.PRESENTATION,
            title=pres.title,
            domain=domain,
            subtitle=pres.subtitle,
            tags=[domain.value, "Presentation"],
            presentation=pres,
            summary=f"{len(pres.slides)}-slide deck: {pres.title}",
        )
