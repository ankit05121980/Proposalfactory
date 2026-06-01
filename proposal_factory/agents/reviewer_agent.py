"""AI Architect Reviewer agent.

Reviews any generated artifact: scores quality, finds gaps, suggests
improvements, recommends diagrams/benchmarks/best-practices, and can apply
non-destructive enrichment (best-practice callouts and references).
"""

from __future__ import annotations

import re

from ..models import Artifact, ReviewFinding, ReviewReport, Section
from ..llm import knowledge_base as kb
from .base import Agent, AgentResult

_BEST_PRACTICE = {
    "security": "Adopt zero-trust, least-privilege and continuous posture management.",
    "data": "Establish data contracts, lineage and quality gates per data product.",
    "cloud": "Apply Well-Architected reviews and FinOps guardrails from day one.",
    "architecture": "Validate the architecture with a thin end-to-end slice early.",
    "testing": "Shift testing left and enforce quality gates in CI/CD.",
    "risk": "Maintain a living risk register reviewed every sprint.",
}

_BENCHMARKS = [
    "Gartner Magic Quadrant leaders for the relevant capability",
    "AWS/Azure/GCP Well-Architected Framework pillars",
    "DORA metrics (deployment frequency, lead time, MTTR, change-fail rate)",
    "Industry top-quartile KPI benchmarks",
]


class ReviewerAgent(Agent):
    name = "Reviewer Agent"
    role = "AI Architect Reviewer"

    def run(self, *, artifact: Artifact, enrich: bool = True, **_) -> AgentResult:
        report = self.review(artifact)
        if enrich:
            self.enrich(artifact, report)
        artifact.review = report
        return AgentResult(
            agent=self.name,
            summary=report.summary(),
            artifacts=[artifact],
            data={"score": report.score, "findings": len(report.findings)},
        )

    # ------------------------------------------------------------------
    def review(self, artifact: Artifact) -> ReviewReport:
        findings: list[ReviewFinding] = []
        words = artifact.word_count()
        pages = artifact.page_estimate()

        # Length vs. target
        if artifact.target_pages and pages < artifact.target_pages * 0.6:
            findings.append(
                ReviewFinding(
                    severity="major",
                    category="completeness",
                    message=f"Document is ~{pages} pages vs target {artifact.target_pages}.",
                    suggestion="Expand sections with more depth, examples and tables.",
                )
            )

        # Section-level checks
        section_titles = {s.title.lower() for s in artifact.sections}
        for s in artifact.sections:
            if s.word_count() < 60:
                findings.append(
                    ReviewFinding(
                        severity="minor",
                        category="completeness",
                        section_title=s.title,
                        message="Section is thin.",
                        suggestion="Add detail, rationale and a supporting table or diagram.",
                    )
                )
            if "todo" in s.body.lower() or "lorem ipsum" in s.body.lower() or "placeholder" in s.body.lower():
                findings.append(
                    ReviewFinding(
                        severity="critical",
                        category="quality",
                        section_title=s.title,
                        message="Placeholder content detected.",
                        suggestion="Replace placeholder with substantive content.",
                    )
                )

        # Expected coverage
        expected = ["risk", "assumption", "security", "architecture"]
        for kw in expected:
            if not any(kw in t for t in section_titles) and not any(
                kw in s.body.lower() for s in artifact.sections
            ):
                findings.append(
                    ReviewFinding(
                        severity="minor",
                        category="coverage",
                        message=f"No explicit coverage of '{kw}'.",
                        suggestion=f"Consider adding {kw}-related content.",
                    )
                )

        # Diagram coverage
        if not artifact.all_diagrams() and artifact.type.value not in {"Knowledge Article"}:
            findings.append(
                ReviewFinding(
                    severity="minor",
                    category="visuals",
                    message="No diagrams attached.",
                    suggestion="Add architecture diagrams to aid comprehension.",
                )
            )

        score = self._score(artifact, findings)
        return ReviewReport(
            artifact_id=artifact.id,
            score=score,
            findings=findings,
            benchmarks=_BENCHMARKS,
        )

    def _score(self, artifact: Artifact, findings: list[ReviewFinding]) -> float:
        penalty = {"info": 0, "minor": 2, "major": 6, "critical": 15}
        score = 100.0
        for f in findings:
            score -= penalty.get(f.severity, 1)
        # reward length & diagrams
        if artifact.all_diagrams():
            score += 2
        if artifact.word_count() > 1500:
            score += 2
        return max(0.0, min(100.0, score))

    # ------------------------------------------------------------------
    def enrich(self, artifact: Artifact, report: ReviewReport) -> None:
        """Append non-destructive best-practice and reference callouts."""

        for s in artifact.sections:
            tl = s.title.lower()
            for key, advice in _BEST_PRACTICE.items():
                if key in tl and "Best practice:" not in s.body:
                    s.body += f"\n\n> **Best practice:** {advice}"
                    break
        # Add a references/benchmarks note to the last section if missing.
        if artifact.sections and "Benchmarks & References" not in {s.title for s in artifact.sections}:
            ref_body = (
                "This artifact aligns with the following references and benchmarks:\n\n"
                + "\n".join(f"- {b}" for b in _BENCHMARKS)
            )
            artifact.sections.append(Section(title="Benchmarks & References", body=ref_body, level=2))
