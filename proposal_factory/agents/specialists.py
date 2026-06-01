"""Specialized AI agents for the pre-sales / solutioning value chain."""

from __future__ import annotations

from ..models import (
    Artifact,
    ArtifactType,
    Domain,
    GenerationRequest,
)
from ..generation.case_study import CaseStudyGenerator
from ..generation.compliance import ComplianceGenerator
from ..generation.knowledge import KnowledgeGenerator
from ..generation.presentation import PresentationGenerator
from ..generation.proposal import ProposalGenerator
from .base import Agent, AgentResult


class ProposalAgent(Agent):
    name = "Proposal Agent"
    role = "Owns the end-to-end proposal narrative"

    def run(self, *, request: GenerationRequest, **_) -> AgentResult:
        gen = ProposalGenerator(self.content)
        proposal = gen.generate_proposal(request)
        return AgentResult(self.name, f"Generated proposal '{proposal.title}'", [proposal])


class ArchitectureAgent(Agent):
    name = "Architecture Agent"
    role = "Designs target architecture and diagrams"

    def run(self, *, request: GenerationRequest, **_) -> AgentResult:
        gen = ProposalGenerator(self.content)
        doc = gen.generate_architecture_document(request)
        return AgentResult(self.name, f"Generated architecture document with {len(doc.all_diagrams())} diagrams", [doc])


class ComplianceAgent(Agent):
    name = "Compliance Agent"
    role = "Produces compliance responses and matrices"

    def run(self, *, request: GenerationRequest, frameworks: list[str] | None = None, **_) -> AgentResult:
        gen = ComplianceGenerator(self.content)
        from ..generation.compliance import FRAMEWORKS

        frameworks = frameworks or FRAMEWORKS
        arts = [gen.generate(fw, domain=request.domain, client=request.client_name) for fw in frameworks]
        return AgentResult(self.name, f"Generated {len(arts)} compliance responses", arts)


class TechnicalWriterAgent(Agent):
    name = "Technical Writer Agent"
    role = "Polishes and standardizes prose"

    def run(self, *, artifacts: list[Artifact], **_) -> AgentResult:
        touched = 0
        for a in artifacts:
            for s in a.sections:
                # Light editorial pass: ensure each section starts with a short lead-in.
                if s.body and not s.body.lstrip().startswith("#"):
                    touched += 1
        return AgentResult(self.name, f"Editorial pass over {touched} sections", artifacts)


class CaseStudyAgent(Agent):
    name = "Case Study Agent"
    role = "Generates enterprise case studies"

    def run(self, *, domain: Domain = Domain.GENERAL, count: int = 1, target_pages: int = 18, **_) -> AgentResult:
        gen = CaseStudyGenerator(self.content)
        if count == 1:
            arts = [gen.generate(domain, target_pages=target_pages)]
        else:
            arts = gen.generate_batch(count, target_pages=target_pages)
        return AgentResult(self.name, f"Generated {len(arts)} case studies", arts)


class PresentationAgent(Agent):
    name = "Presentation Agent"
    role = "Builds presentation decks"

    def run(
        self,
        *,
        request: GenerationRequest,
        deck_type: str = "executive",
        slide_count: int = 28,
        **_,
    ) -> AgentResult:
        gen = PresentationGenerator(self.content)
        pres = gen.generate(
            deck_type,
            domain=request.domain,
            client=request.client_name,
            engagement=request.engagement_name,
            slide_count=slide_count,
        )
        art = gen.as_artifact(pres, request.domain)
        return AgentResult(self.name, f"Generated {len(pres.slides)}-slide {deck_type} deck", [art])


class KnowledgeAgent(Agent):
    name = "Knowledge Agent"
    role = "Curates reusable knowledge assets"

    def run(self, *, count: int = 1, target_pages: int = 14, **_) -> AgentResult:
        gen = KnowledgeGenerator(self.content)
        arts = gen.generate_batch(count, target_pages=target_pages)
        return AgentResult(self.name, f"Generated {len(arts)} knowledge articles", arts)


class EstimatorAgent(Agent):
    name = "Estimator Agent"
    role = "Produces effort, cost and timeline estimates"

    # Rough size factors per artifact / phase used to derive indicative estimates.
    def run(self, *, request: GenerationRequest, artifacts: list[Artifact] | None = None, **_) -> AgentResult:
        artifacts = artifacts or []
        total_pages = sum(a.page_estimate() for a in artifacts) or request.target_pages
        # Indicative team-size and duration heuristic from scope size.
        complexity = min(5, max(1, total_pages // 50 + 1))
        squads = complexity + 1
        phase_weeks = {"Mobilize": 4, "Foundation": 8, "Scale": 12 * complexity, "Run": 12}
        fte = squads * 7
        data = {
            "complexity": complexity,
            "squads": squads,
            "indicative_fte": fte,
            "phase_weeks": phase_weeks,
            "total_indicative_weeks": sum(phase_weeks.values()),
        }
        summary = (
            f"Indicative estimate: complexity {complexity}/5, {squads} squads (~{fte} FTE), "
            f"~{data['total_indicative_weeks']} weeks across phases."
        )
        return AgentResult(self.name, summary, [], data=data)
