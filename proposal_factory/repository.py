"""Artifact repository with persistence, search indexing and content expansion.

The repository is the central store for everything the platform produces. It
persists artifacts to disk as JSON, keeps the search engine and knowledge graph
in sync, and implements the *continuous content expansion* loop that grows the
repository toward the configured targets (documents, case studies, knowledge
articles, templates, reusable components).
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .config import Settings, get_settings
from .generation.case_study import CASE_STUDY_DOMAINS, CaseStudyGenerator
from .generation.compliance import ComplianceGenerator
from .generation.content_engine import ContentEngine
from .generation.knowledge import KnowledgeGenerator
from .generation.rfp_intelligence import RFPIntelligenceGenerator
from .models import Artifact, ArtifactType, Domain
from .search import SearchEngine


@dataclass
class RepositoryTargets:
    documents: int = 5000
    architecture_templates: int = 500
    proposal_templates: int = 500
    case_studies: int = 1000
    reusable_components: int = 10000


@dataclass
class RepositoryStats:
    total: int = 0
    by_type: dict[str, int] = field(default_factory=dict)
    by_domain: dict[str, int] = field(default_factory=dict)
    targets_met: dict[str, bool] = field(default_factory=dict)


class Repository:
    def __init__(self, settings: Settings | None = None, content: ContentEngine | None = None) -> None:
        self.settings = settings or get_settings()
        self.content = content or ContentEngine(self.settings)
        self.search = SearchEngine()
        self._artifacts: dict[str, Artifact] = {}
        self._store = self.settings.artifacts_dir
        self.targets = RepositoryTargets()
        self.case_study_gen = CaseStudyGenerator(self.content)
        self.knowledge_gen = KnowledgeGenerator(self.content)
        self.compliance_gen = ComplianceGenerator(self.content)
        self.rfp_gen = RFPIntelligenceGenerator(self.content)

    # ------------------------------------------------------------------
    def add(self, artifact: Artifact, persist: bool = True) -> Artifact:
        self._artifacts[artifact.id] = artifact
        self.search.index(artifact)
        if persist:
            self._persist(artifact)
        return artifact

    def add_many(self, artifacts: list[Artifact], persist: bool = True) -> None:
        for a in artifacts:
            self.add(a, persist=persist)

    def get(self, artifact_id: str) -> Artifact | None:
        return self._artifacts.get(artifact_id)

    def all(self) -> list[Artifact]:
        return list(self._artifacts.values())

    def by_type(self, t: ArtifactType) -> list[Artifact]:
        return [a for a in self._artifacts.values() if a.type == t]

    def __len__(self) -> int:
        return len(self._artifacts)

    # Persistence -------------------------------------------------------
    def _persist(self, artifact: Artifact) -> None:
        path = self._store / f"{artifact.id}.json"
        path.write_text(artifact.model_dump_json(indent=2), encoding="utf-8")

    def load(self) -> int:
        count = 0
        for path in sorted(self._store.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                artifact = Artifact.model_validate(data)
                self.add(artifact, persist=False)
                count += 1
            except Exception:
                continue
        return count

    # Stats -------------------------------------------------------------
    def stats(self) -> RepositoryStats:
        by_type: Counter = Counter()
        by_domain: Counter = Counter()
        for a in self._artifacts.values():
            by_type[a.type.value] += 1
            by_domain[a.domain.value] += 1
        components = self._component_count()
        arch_templates = by_type.get(ArtifactType.ARCHITECTURE.value, 0)
        prop_templates = (
            by_type.get(ArtifactType.PROPOSAL_SECTION.value, 0)
            + by_type.get(ArtifactType.RFP_TEMPLATE.value, 0)
        )
        targets_met = {
            "documents": len(self._artifacts) >= self.targets.documents,
            "architecture_templates": arch_templates >= self.targets.architecture_templates,
            "proposal_templates": prop_templates >= self.targets.proposal_templates,
            "case_studies": by_type.get(ArtifactType.CASE_STUDY.value, 0) >= self.targets.case_studies,
            "reusable_components": components >= self.targets.reusable_components,
        }
        return RepositoryStats(
            total=len(self._artifacts),
            by_type=dict(by_type),
            by_domain=dict(by_domain),
            targets_met=targets_met,
        )

    def _component_count(self) -> int:
        """A 'reusable component' = a section or a slide across all artifacts."""

        total = 0
        for a in self._artifacts.values():
            total += sum(len(list(s.iter_sections())) for s in a.sections)
            if a.presentation:
                total += len(a.presentation.slides)
        return total

    # ------------------------------------------------------------------
    # Continuous content expansion
    # ------------------------------------------------------------------
    def gap_analysis(self) -> dict:
        """Identify missing industries / technologies / artifact types."""

        stats = self.stats()
        covered_domains = {d for d, c in stats.by_domain.items() if c > 0}
        missing_domains = [d.value for d in Domain if d.value not in covered_domains and d != Domain.GENERAL]

        covered_topics = {a.metadata.get("topic") for a in self.by_type(ArtifactType.KNOWLEDGE_ARTICLE)}
        all_topics = [t for _, t in self.knowledge_gen.topics()]
        missing_topics = [t for t in all_topics if t not in covered_topics]

        covered_fw = {a.metadata.get("framework") for a in self.by_type(ArtifactType.COMPLIANCE_RESPONSE)}
        from .generation.compliance import FRAMEWORKS

        missing_fw = [f for f in FRAMEWORKS if f not in covered_fw]

        return {
            "missing_domains": missing_domains,
            "missing_topics": missing_topics,
            "missing_frameworks": missing_fw,
            "targets_met": stats.targets_met,
            "totals": {"documents": stats.total, "by_type": stats.by_type},
        }

    def expand(self, max_new: int = 50, target_pages: dict | None = None) -> dict:
        """Run one expansion iteration, generating up to ``max_new`` artifacts.

        Generation is prioritised by the largest gaps relative to targets.
        Returns a summary of what was produced.
        """

        target_pages = target_pages or {}
        produced: list[Artifact] = []
        stats = self.stats()

        def remaining(kind_target: int, current: int) -> int:
            return max(0, kind_target - current)

        # Priorities, each a (need, generator) pair.
        plan: list[tuple[int, str]] = []
        plan.append((remaining(self.targets.case_studies, stats.by_type.get(ArtifactType.CASE_STUDY.value, 0)), "case_study"))
        plan.append((remaining(1000, stats.by_type.get(ArtifactType.KNOWLEDGE_ARTICLE.value, 0)), "knowledge"))
        plan.append((remaining(self.targets.proposal_templates, stats.by_type.get(ArtifactType.PROPOSAL_SECTION.value, 0)), "proposal_section"))
        plan.append((remaining(self.targets.architecture_templates, stats.by_type.get(ArtifactType.RFP_TEMPLATE.value, 0)), "rfp_template"))
        plan.sort(reverse=True)

        budget = max_new
        for need, kind in plan:
            if budget <= 0:
                break
            n = min(need, budget) if need else 0
            if n <= 0:
                continue
            if kind == "case_study":
                produced.extend(self.case_study_gen.generate_batch(n, target_pages=target_pages.get("case_study", 16)))
            elif kind == "knowledge":
                produced.extend(self.knowledge_gen.generate_batch(n, target_pages=target_pages.get("knowledge", 12)))
            elif kind == "proposal_section":
                produced.extend(self.rfp_gen.generate_proposal_library(n))
            elif kind == "rfp_template":
                produced.extend(self.rfp_gen.generate_repository(rfp_count=n, rfi_count=0, rfq_count=0))
            budget -= n

        self.add_many(produced)
        return {
            "produced": len(produced),
            "types": dict(Counter(a.type.value for a in produced)),
            "repository_total": len(self._artifacts),
        }

    def expand_until(self, target_documents: int, batch: int = 100, max_iterations: int = 200) -> dict:
        """Keep expanding until the document target is met (or iterations run out)."""

        iterations = 0
        while len(self._artifacts) < target_documents and iterations < max_iterations:
            before = len(self._artifacts)
            self.expand(max_new=batch)
            iterations += 1
            if len(self._artifacts) == before:
                break
        return {"total": len(self._artifacts), "iterations": iterations, "target": target_documents}
