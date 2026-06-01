"""Agent orchestrator.

Coordinates the AI agent team so they collaborate automatically to build a
complete proposal package from a :class:`GenerationRequest`, then runs the
reviewer over every artifact and applies enrichment.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..generation.content_engine import ContentEngine
from ..models import Artifact, ArtifactType, GenerationRequest, ProposalPackage
from .base import AgentResult
from .reviewer_agent import ReviewerAgent
from .specialists import (
    ArchitectureAgent,
    CaseStudyAgent,
    ComplianceAgent,
    EstimatorAgent,
    KnowledgeAgent,
    PresentationAgent,
    ProposalAgent,
    TechnicalWriterAgent,
)


@dataclass
class OrchestrationLog:
    steps: list[dict] = field(default_factory=list)

    def add(self, agent: str, summary: str, **data) -> None:
        self.steps.append({"agent": agent, "summary": summary, **data})


class AgentOrchestrator:
    """Coordinates the full AI pre-sales / solutioning team."""

    def __init__(self, content: ContentEngine | None = None) -> None:
        self.content = content or ContentEngine()
        self.proposal = ProposalAgent(self.content)
        self.architecture = ArchitectureAgent(self.content)
        self.compliance = ComplianceAgent(self.content)
        self.writer = TechnicalWriterAgent(self.content)
        self.case_study = CaseStudyAgent(self.content)
        self.presentation = PresentationAgent(self.content)
        self.knowledge = KnowledgeAgent(self.content)
        self.estimator = EstimatorAgent(self.content)
        self.reviewer = ReviewerAgent(self.content)

    def agents(self) -> list[str]:
        return [
            a.name
            for a in (
                self.proposal,
                self.architecture,
                self.compliance,
                self.writer,
                self.case_study,
                self.presentation,
                self.knowledge,
                self.estimator,
                self.reviewer,
            )
        ]

    # ------------------------------------------------------------------
    def build_package(self, request: GenerationRequest) -> tuple[ProposalPackage, OrchestrationLog]:
        log = OrchestrationLog()
        pkg = ProposalPackage(
            client_name=request.client_name,
            engagement_name=request.engagement_name,
            domain=request.domain,
        )
        include = request.include or [
            ArtifactType.PROPOSAL,
            ArtifactType.ARCHITECTURE,
            ArtifactType.COMPLIANCE_RESPONSE,
        ]

        def step(result: AgentResult) -> None:
            for art in result.artifacts:
                pkg.add(art)
            log.add(result.agent, result.summary, **result.data)

        if ArtifactType.PROPOSAL in include:
            step(self.proposal.run(request=request))
        if ArtifactType.ARCHITECTURE in include:
            step(self.architecture.run(request=request))
        if ArtifactType.COMPLIANCE_RESPONSE in include:
            step(self.compliance.run(request=request))
        if ArtifactType.CASE_STUDY in include:
            step(self.case_study.run(domain=request.domain, count=1))
        if ArtifactType.KNOWLEDGE_ARTICLE in include:
            step(self.knowledge.run(count=2))

        # Technical writer editorial pass over everything produced so far.
        # Only log the pass -- do not re-add the artifacts to the package.
        writer_result = self.writer.run(artifacts=list(pkg.artifacts))
        log.add(writer_result.agent, writer_result.summary)

        # Estimator uses the produced artifacts to size the engagement.
        est = self.estimator.run(request=request, artifacts=list(pkg.artifacts))
        log.add(est.agent, est.summary, **est.data)

        # Presentation summarises the package.
        if request.generate_presentation:
            step(self.presentation.run(request=request, deck_type="proposal"))

        # Reviewer reviews + enriches every artifact.
        if request.run_review:
            for art in list(pkg.artifacts):
                res = self.reviewer.run(artifact=art, enrich=True)
                log.add(res.agent, f"{art.title}: {res.summary}", **res.data)

        return pkg, log
