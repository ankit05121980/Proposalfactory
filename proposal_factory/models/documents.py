"""Core domain models.

These models describe everything the platform produces: the input documents a
user uploads, the generated artifacts (proposals, case studies, knowledge
articles, compliance responses, architecture documents), the diagrams and
presentations attached to them, and the AI review reports.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


def _uid() -> str:
    return uuid.uuid4().hex[:12]


def _now() -> datetime:
    return datetime.now(timezone.utc)


class InputDocumentType(str, Enum):
    RFP = "RFP"
    RFI = "RFI"
    RFQ = "RFQ"
    SOW = "SOW"
    CLIENT_REQUIREMENTS = "Client Requirements"
    BRD = "BRD"
    FRD = "FRD"
    EXISTING_PROPOSAL = "Existing Proposal"
    ARCHITECTURE = "Architecture Document"
    SECURITY = "Security Requirements"
    COMPLIANCE = "Compliance Requirements"
    OTHER = "Other"


class ArtifactType(str, Enum):
    PROPOSAL = "Proposal"
    RFI_RESPONSE = "RFI Response"
    RFP_RESPONSE = "RFP Response"
    SOW = "Statement of Work"
    SOLUTION_DESIGN = "Solution Design Document"
    ARCHITECTURE = "Architecture Document"
    COMPLIANCE_RESPONSE = "Compliance Response"
    CASE_STUDY = "Case Study"
    KNOWLEDGE_ARTICLE = "Knowledge Article"
    PRESENTATION = "Presentation"
    PROPOSAL_SECTION = "Proposal Section"
    RFP_TEMPLATE = "RFP Template"


class Domain(str, Enum):
    BANKING = "Banking"
    HEALTHCARE = "Healthcare"
    GOVERNMENT = "Government"
    TELECOM = "Telecom"
    RETAIL = "Retail"
    INSURANCE = "Insurance"
    MANUFACTURING = "Manufacturing"
    LOGISTICS = "Logistics"
    ENERGY = "Energy"
    EDUCATION = "Education"
    GENERAL = "General"


class DiagramFormat(str, Enum):
    PLANTUML = "plantuml"
    MERMAID = "mermaid"
    DRAWIO = "drawio"
    SVG = "svg"


class Diagram(BaseModel):
    """An editable diagram rendered in one of the supported notations."""

    id: str = Field(default_factory=_uid)
    title: str
    kind: str = "architecture"  # business / application / data / network ...
    fmt: DiagramFormat = DiagramFormat.MERMAID
    content: str = ""

    def filename(self) -> str:
        ext = {
            DiagramFormat.PLANTUML: "puml",
            DiagramFormat.MERMAID: "mmd",
            DiagramFormat.DRAWIO: "drawio",
            DiagramFormat.SVG: "svg",
        }[self.fmt]
        safe = "".join(c if c.isalnum() else "_" for c in self.title).strip("_").lower()
        return f"{safe or 'diagram'}_{self.id}.{ext}"


class Section(BaseModel):
    """A section of a generated document.

    Sections form a tree so documents can be arbitrarily deep. ``body`` holds
    the actual prose (markdown). ``diagrams`` and ``tables`` attach structured
    artifacts to the section.
    """

    id: str = Field(default_factory=_uid)
    title: str
    body: str = ""
    level: int = 1
    diagrams: list[Diagram] = Field(default_factory=list)
    tables: list[dict[str, Any]] = Field(default_factory=list)
    subsections: list["Section"] = Field(default_factory=list)

    def word_count(self) -> int:
        total = len(self.body.split())
        for sub in self.subsections:
            total += sub.word_count()
        return total

    def iter_sections(self):
        yield self
        for sub in self.subsections:
            yield from sub.iter_sections()


class ReviewFinding(BaseModel):
    severity: str = "info"  # info / minor / major / critical
    category: str = "quality"
    section_title: str | None = None
    message: str = ""
    suggestion: str = ""


class ReviewReport(BaseModel):
    id: str = Field(default_factory=_uid)
    artifact_id: str
    reviewer: str = "AI Architect Reviewer"
    score: float = 0.0  # 0-100 quality score
    findings: list[ReviewFinding] = Field(default_factory=list)
    benchmarks: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=_now)

    def summary(self) -> str:
        counts: dict[str, int] = {}
        for f in self.findings:
            counts[f.severity] = counts.get(f.severity, 0) + 1
        parts = [f"{v} {k}" for k, v in sorted(counts.items())]
        return f"Quality score {self.score:.1f}/100; findings: " + (", ".join(parts) or "none")


class Slide(BaseModel):
    title: str
    bullets: list[str] = Field(default_factory=list)
    speaker_notes: str = ""
    diagram: Diagram | None = None


class Presentation(BaseModel):
    id: str = Field(default_factory=_uid)
    title: str
    subtitle: str = ""
    slides: list[Slide] = Field(default_factory=list)


class Artifact(BaseModel):
    """A generated document / knowledge asset."""

    id: str = Field(default_factory=_uid)
    type: ArtifactType
    title: str
    domain: Domain = Domain.GENERAL
    subtitle: str = ""
    tags: list[str] = Field(default_factory=list)
    summary: str = ""
    sections: list[Section] = Field(default_factory=list)
    diagrams: list[Diagram] = Field(default_factory=list)
    presentation: Presentation | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    review: ReviewReport | None = None
    created_at: datetime = Field(default_factory=_now)
    target_pages: int = 0

    # Derived ---------------------------------------------------------------
    def word_count(self) -> int:
        return sum(s.word_count() for s in self.sections)

    def page_estimate(self, words_per_page: int = 450) -> int:
        wc = self.word_count()
        return max(1, round(wc / max(1, words_per_page)))

    def all_diagrams(self) -> list[Diagram]:
        out = list(self.diagrams)
        for s in self.sections:
            for sub in s.iter_sections():
                out.extend(sub.diagrams)
        return out

    def text(self) -> str:
        """Flatten the artifact into plain text (used for search indexing)."""

        parts = [self.title, self.subtitle, self.summary, " ".join(self.tags)]
        for s in self.sections:
            for sub in s.iter_sections():
                parts.append(sub.title)
                parts.append(sub.body)
        return "\n".join(p for p in parts if p)


class ProposalPackage(BaseModel):
    """A complete proposal package built from a set of input documents."""

    id: str = Field(default_factory=_uid)
    client_name: str = "Client"
    engagement_name: str = "Engagement"
    domain: Domain = Domain.GENERAL
    artifacts: list[Artifact] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=_now)

    def add(self, artifact: Artifact) -> Artifact:
        self.artifacts.append(artifact)
        return artifact

    def by_type(self, t: ArtifactType) -> list[Artifact]:
        return [a for a in self.artifacts if a.type == t]


class InputDocument(BaseModel):
    id: str = Field(default_factory=_uid)
    type: InputDocumentType = InputDocumentType.OTHER
    filename: str = ""
    text: str = ""
    requirements: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class GenerationRequest(BaseModel):
    """A request to generate a proposal package from input documents."""

    client_name: str = "Acme Corporation"
    engagement_name: str = "Digital Transformation Programme"
    domain: Domain = Domain.GENERAL
    documents: list[InputDocument] = Field(default_factory=list)
    # Document types to include in the package (defaults to the full set).
    include: list[ArtifactType] = Field(default_factory=list)
    target_pages: int = 60
    generate_presentation: bool = True
    run_review: bool = True


Section.model_rebuild()
