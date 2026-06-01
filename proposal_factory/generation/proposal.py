"""Proposal package generation.

Builds the full set of proposal documents described in the brief, distributing
the requested page budget across sections and attaching architecture diagrams.
"""

from __future__ import annotations

from ..models import (
    Artifact,
    ArtifactType,
    Diagram,
    DiagramFormat,
    Domain,
    GenerationRequest,
    InputDocument,
    ProposalPackage,
    Section,
)
from .content_engine import ContentEngine
from .diagrams import diagram_factory

# (title, kind, weight, diagram-kind or None)
PROPOSAL_SECTIONS: list[tuple[str, str, float, str | None]] = [
    ("Executive Summary", "executive_summary", 1.0, None),
    ("Understanding of Requirements", "understanding", 1.0, None),
    ("Current State Assessment", "current_state", 1.0, None),
    ("Future State Vision", "future_state", 1.0, "business"),
    ("Solution Approach", "solution_approach", 1.2, None),
    ("Technical Architecture", "technical_architecture", 1.3, "application"),
    ("Application Architecture", "application_architecture", 1.0, "application"),
    ("Data Architecture", "data_architecture", 1.0, "data"),
    ("Security Architecture", "security_architecture", 1.0, "security"),
    ("Integration Architecture", "integration_architecture", 1.0, "application"),
    ("Cloud Architecture", "cloud_architecture", 1.0, "cloud"),
    ("Implementation Roadmap", "roadmap", 1.0, None),
    ("Project Plan", "project_plan", 1.0, None),
    ("Migration Strategy", "migration", 1.0, None),
    ("Testing Strategy", "testing", 1.0, None),
    ("Support Model", "support_model", 0.8, None),
    ("Risk Register", "risk_register", 0.8, None),
    ("Assumptions", "assumptions", 0.5, None),
    ("Dependencies", "dependencies", 0.5, None),
    ("Commercial Inputs", "commercial", 0.6, None),
    ("Compliance Matrix", "compliance_matrix", 0.8, None),
]

ARCHITECTURE_SECTIONS = [
    ("Business Architecture", "business"),
    ("Application Architecture", "application"),
    ("Data Architecture", "data"),
    ("Cloud Architecture", "cloud"),
    ("Infrastructure Architecture", "infrastructure"),
    ("Network Architecture", "network"),
    ("Security Architecture", "security"),
    ("AI Architecture", "ai"),
]


class ProposalGenerator:
    def __init__(self, content: ContentEngine | None = None) -> None:
        self.content = content or ContentEngine()

    # ------------------------------------------------------------------
    def generate_package(self, request: GenerationRequest) -> ProposalPackage:
        pkg = ProposalPackage(
            client_name=request.client_name,
            engagement_name=request.engagement_name,
            domain=request.domain,
        )
        requirements = self._collect_requirements(request.documents)

        include = request.include or [
            ArtifactType.PROPOSAL,
            ArtifactType.ARCHITECTURE,
            ArtifactType.COMPLIANCE_RESPONSE,
        ]

        if ArtifactType.PROPOSAL in include:
            pkg.add(self.generate_proposal(request, requirements))
        if ArtifactType.SOLUTION_DESIGN in include:
            pkg.add(self.generate_proposal(request, requirements, as_type=ArtifactType.SOLUTION_DESIGN))
        if ArtifactType.ARCHITECTURE in include:
            pkg.add(self.generate_architecture_document(request))
        return pkg

    def _collect_requirements(self, documents: list[InputDocument]) -> list[str]:
        reqs: list[str] = []
        for d in documents:
            reqs.extend(d.requirements)
        # de-dup preserving order
        seen: set[str] = set()
        out = []
        for r in reqs:
            if r.lower() not in seen:
                seen.add(r.lower())
                out.append(r)
        return out

    # ------------------------------------------------------------------
    def generate_proposal(
        self,
        request: GenerationRequest,
        requirements: list[str] | None = None,
        as_type: ArtifactType = ArtifactType.PROPOSAL,
    ) -> Artifact:
        requirements = requirements if requirements is not None else self._collect_requirements(request.documents)
        title = f"{request.engagement_name} — {as_type.value}"
        artifact = Artifact(
            type=as_type,
            title=title,
            domain=request.domain,
            subtitle=f"Prepared for {request.client_name}",
            target_pages=request.target_pages,
            tags=[request.domain.value, as_type.value],
            metadata={
                "client": request.client_name,
                "engagement": request.engagement_name,
                "requirement_count": len(requirements),
            },
        )

        total_weight = sum(w for _, _, w, _ in PROPOSAL_SECTIONS)
        for title_, kind, weight, diagram_kind in PROPOSAL_SECTIONS:
            pages = request.target_pages * (weight / total_weight)
            target_words = max(180, self.content.words_for_pages(pages))
            section = self.content.write_section(
                title_,
                kind=kind,
                domain=request.domain,
                client=request.client_name,
                engagement=request.engagement_name,
                target_words=target_words,
                requirements=requirements if kind in {"understanding", "compliance_matrix"} else None,
            )
            if diagram_kind:
                section.diagrams.extend(
                    [
                        diagram_factory.build(diagram_kind, DiagramFormat.MERMAID),
                        diagram_factory.build(diagram_kind, DiagramFormat.PLANTUML),
                    ]
                )
            artifact.sections.append(section)

        artifact.summary = self._first_para(artifact)
        return artifact

    def generate_architecture_document(self, request: GenerationRequest) -> Artifact:
        artifact = Artifact(
            type=ArtifactType.ARCHITECTURE,
            title=f"{request.engagement_name} — Architecture Document",
            domain=request.domain,
            subtitle=f"Prepared for {request.client_name}",
            target_pages=max(30, request.target_pages // 2),
            tags=[request.domain.value, "Architecture"],
            metadata={"client": request.client_name, "engagement": request.engagement_name},
        )
        per_section_pages = artifact.target_pages / len(ARCHITECTURE_SECTIONS)
        target_words = max(220, self.content.words_for_pages(per_section_pages))
        for title_, kind in ARCHITECTURE_SECTIONS:
            section_kind = {
                "business": "future_state",
                "application": "application_architecture",
                "data": "data_architecture",
                "cloud": "cloud_architecture",
                "security": "security_architecture",
                "infrastructure": "technical_architecture",
                "network": "integration_architecture",
                "ai": "generic",
            }.get(kind, "generic")
            section = self.content.write_section(
                title_,
                kind=section_kind,
                domain=request.domain,
                client=request.client_name,
                engagement=request.engagement_name,
                target_words=target_words,
            )
            # attach all four diagram formats for architecture docs
            section.diagrams.extend(diagram_factory.build_all_formats(kind, title_))
            artifact.sections.append(section)
            artifact.diagrams.append(diagram_factory.build(kind, DiagramFormat.SVG, title_))
        artifact.summary = self._first_para(artifact)
        return artifact

    def _first_para(self, artifact: Artifact) -> str:
        for s in artifact.sections:
            for line in s.body.splitlines():
                line = line.strip()
                if line and not line.startswith("#") and not line.startswith("|"):
                    return line[:400]
        return artifact.subtitle
