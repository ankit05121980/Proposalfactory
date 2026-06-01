"""RFP Intelligence engine.

Generates a repository of sample RFPs/RFIs/RFQs, analyses patterns across them,
and produces reusable response templates and proposal content library sections.
"""

from __future__ import annotations

import random
from collections import Counter

from ..models import Artifact, ArtifactType, Domain, Section
from ..llm import knowledge_base as kb
from .content_engine import ContentEngine

_RFP_SECTIONS = [
    "Introduction & Background",
    "Scope of Work",
    "Functional Requirements",
    "Non-Functional Requirements",
    "Technical Requirements",
    "Security & Compliance Requirements",
    "Implementation & Timeline",
    "Commercial & Pricing",
    "Vendor Qualifications",
    "Evaluation Criteria",
]

PROPOSAL_LIBRARY_SECTIONS = [
    ("Company Overview", "generic"),
    ("Project Approach", "solution_approach"),
    ("Architecture Approach", "technical_architecture"),
    ("Testing Approach", "testing"),
    ("Support Approach", "support_model"),
    ("Migration Approach", "migration"),
    ("AI Strategy", "generic"),
    ("Data Strategy", "data_architecture"),
    ("Security Approach", "security_architecture"),
    ("Delivery Methodology", "solution_approach"),
    ("Quality Assurance", "testing"),
    ("Risk Management", "risk_register"),
]


class RFPIntelligenceGenerator:
    def __init__(self, content: ContentEngine | None = None) -> None:
        self.content = content or ContentEngine()

    # ------------------------------------------------------------------
    def generate_rfp(self, kind: ArtifactType, domain: Domain, index: int) -> Artifact:
        rng = random.Random(f"{kind.value}-{domain.value}-{index}")
        d = kb.domain_data(domain.value)
        driver = rng.choice(d["drivers"])
        title = f"{domain.value} {kind.value.replace('Template','').strip()} #{index+1}: {driver.title()}"
        artifact = Artifact(
            type=kind,
            title=title,
            domain=domain,
            subtitle=f"Sample {kind.value}",
            tags=[domain.value, kind.value, "Sample"],
            metadata={"driver": driver, "index": index},
        )
        sections = _RFP_SECTIONS if kind == ArtifactType.RFP_TEMPLATE else _RFP_SECTIONS[:6]
        for sec in sections:
            body = self._requirement_block(rng, d, driver, sec)
            artifact.sections.append(Section(title=sec, body=body, level=2))
        artifact.summary = f"Sample {kind.value} for {domain.value} focused on {driver}."
        return artifact

    def _requirement_block(self, rng, d, driver, section) -> str:
        verbs = ["shall", "must", "should", "is required to"]
        reqs = []
        for _ in range(rng.randint(4, 7)):
            system = rng.choice(d["systems"])
            verb = rng.choice(verbs)
            reqs.append(
                f"- The solution {verb} support {rng.choice(d['drivers'])} for the {system}, "
                f"compliant with {rng.choice(d['regulations'])}."
            )
        return f"This section sets out requirements relating to {section.lower()} in the context of {driver}.\n\n" + "\n".join(reqs)

    def generate_repository(
        self, rfp_count: int = 50, rfi_count: int = 25, rfq_count: int = 25
    ) -> list[Artifact]:
        domains = list(Domain)[:-1]  # exclude GENERAL
        out: list[Artifact] = []
        for n, kind in (
            (rfp_count, ArtifactType.RFP_TEMPLATE),
            (rfi_count, ArtifactType.RFI_RESPONSE),
            (rfq_count, ArtifactType.RFP_RESPONSE),
        ):
            for i in range(n):
                domain = domains[i % len(domains)]
                out.append(self.generate_rfp(kind, domain, i))
        return out

    # ------------------------------------------------------------------
    def analyze_patterns(self, rfps: list[Artifact]) -> dict:
        """Analyse a corpus of RFPs and surface common patterns."""

        section_counter: Counter = Counter()
        domain_counter: Counter = Counter()
        keyword_counter: Counter = Counter()
        for r in rfps:
            domain_counter[r.domain.value] += 1
            for s in r.sections:
                section_counter[s.title] += 1
            for word in r.text().lower().split():
                w = "".join(c for c in word if c.isalpha())
                if len(w) > 5:
                    keyword_counter[w] += 1
        return {
            "total": len(rfps),
            "common_sections": section_counter.most_common(10),
            "by_domain": dict(domain_counter),
            "top_keywords": keyword_counter.most_common(20),
            "recommended_template_sections": [s for s, _ in section_counter.most_common(8)],
        }

    # ------------------------------------------------------------------
    def generate_proposal_library(self, count: int) -> list[Artifact]:
        """Generate reusable proposal sections across domains."""

        domains = list(Domain)
        out: list[Artifact] = []
        i = 0
        while len(out) < count:
            name, kind = PROPOSAL_LIBRARY_SECTIONS[i % len(PROPOSAL_LIBRARY_SECTIONS)]
            domain = domains[i % len(domains)]
            section = self.content.write_section(
                name, kind=kind, domain=domain, target_words=300
            )
            art = Artifact(
                type=ArtifactType.PROPOSAL_SECTION,
                title=f"{name} ({domain.value})",
                domain=domain,
                subtitle="Reusable proposal section",
                tags=[domain.value, "Library", name],
                sections=[section],
                summary=f"Reusable '{name}' section tailored for {domain.value}.",
                metadata={"reuse_name": name},
            )
            out.append(art)
            i += 1
        return out
