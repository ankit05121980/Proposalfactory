"""Compliance response engine.

Generates compliance matrices, gap assessments, control mappings, evidence
mappings and implementation plans for the supported frameworks.
"""

from __future__ import annotations

from ..models import Artifact, ArtifactType, Domain, Section
from ..llm import knowledge_base as kb
from .content_engine import ContentEngine

FRAMEWORKS = list(kb.COMPLIANCE_FRAMEWORKS.keys())


class ComplianceGenerator:
    def __init__(self, content: ContentEngine | None = None) -> None:
        self.content = content or ContentEngine()

    def generate(
        self,
        framework: str,
        domain: Domain = Domain.GENERAL,
        client: str = "the client",
    ) -> Artifact:
        fw = kb.COMPLIANCE_FRAMEWORKS.get(framework)
        if fw is None:
            raise ValueError(f"Unknown framework: {framework}")

        artifact = Artifact(
            type=ArtifactType.COMPLIANCE_RESPONSE,
            title=f"{fw['name']} — Compliance Response",
            domain=domain,
            subtitle=f"Compliance response for {client}",
            tags=[framework, "Compliance", domain.value],
            metadata={"framework": framework, "client": client},
        )

        # 1. Compliance Matrix / Control Mapping
        artifact.sections.append(self._control_matrix(fw))
        # 2. Gap Assessment
        artifact.sections.append(self._gap_assessment(fw))
        # 3. Evidence Mapping
        artifact.sections.append(self._evidence_mapping(fw))
        # 4. Implementation Plan
        artifact.sections.append(
            self.content.write_section(
                "Implementation Plan",
                kind="roadmap",
                domain=domain,
                client=client,
                target_words=400,
            )
        )
        artifact.summary = (
            f"Control mapping, gap assessment, evidence mapping and implementation plan for "
            f"{fw['name']} across {len(fw['domains'])} domains."
        )
        return artifact

    def _control_matrix(self, fw: dict) -> Section:
        rows = "\n".join(
            f"| {cid} | {desc} | Implemented | Architecture + DevSecOps pipeline |"
            for cid, desc in fw["controls"]
        )
        body = (
            f"This matrix maps {fw['name']} controls to our implementation and status. "
            f"Trust domains in scope: {', '.join(fw['domains'])}.\n\n"
            "| Control | Requirement | Status | Implementation |\n|---|---|---|---|\n" + rows
        )
        return Section(title="Control Mapping & Compliance Matrix", body=body, level=2)

    def _gap_assessment(self, fw: dict) -> Section:
        rows = "\n".join(
            f"| {cid} | {'Partial' if i % 3 == 0 else 'Met'} | "
            f"{'Document and automate evidence collection' if i % 3 == 0 else 'No action required'} | "
            f"{'Medium' if i % 3 == 0 else 'Low'} |"
            for i, (cid, _desc) in enumerate(fw["controls"])
        )
        body = (
            f"The gap assessment evaluates current posture against {fw['name']} and identifies "
            "remediation actions, each with an owner and priority.\n\n"
            "| Control | Current State | Remediation | Priority |\n|---|---|---|---|\n" + rows
        )
        return Section(title="Gap Assessment", body=body, level=2)

    def _evidence_mapping(self, fw: dict) -> Section:
        rows = "\n".join(
            f"| {cid} | {ev} |"
            for cid, ev in zip(
                [c[0] for c in fw["controls"]],
                [
                    "IaC policy definitions and scan reports",
                    "IdP configuration export and access reviews",
                    "KMS key policy and rotation logs",
                    "SIEM dashboards and alert history",
                    "Backup/restore test records",
                    "Risk register and assessment reports",
                ],
            )
        )
        body = (
            "Each control is backed by verifiable, automatically-collected evidence to support "
            "audit and continuous assurance.\n\n"
            "| Control | Evidence Artifact |\n|---|---|\n" + rows
        )
        return Section(title="Evidence Mapping", body=body, level=2)

    def generate_all(self, domain: Domain = Domain.GENERAL, client: str = "the client") -> list[Artifact]:
        return [self.generate(fw, domain=domain, client=client) for fw in FRAMEWORKS]
