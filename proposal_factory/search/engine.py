"""Unified search engine combining vector, semantic and knowledge-graph search."""

from __future__ import annotations

from ..models import Artifact
from .knowledge_graph import KnowledgeGraph
from .vector_store import SearchHit, VectorStore


class SearchEngine:
    """Indexes artifacts and exposes semantic / vector / graph search."""

    def __init__(self) -> None:
        self.vectors = VectorStore()
        self.graph = KnowledgeGraph()
        self._artifacts: dict[str, Artifact] = {}

    def index(self, artifact: Artifact) -> None:
        self._artifacts[artifact.id] = artifact
        self.vectors.add(
            artifact.id,
            artifact.text(),
            metadata={
                "title": artifact.title,
                "type": artifact.type.value,
                "domain": artifact.domain.value,
                "tags": artifact.tags,
            },
        )
        self.graph.index_artifact(artifact)

    def index_many(self, artifacts: list[Artifact]) -> None:
        for a in artifacts:
            self.index(a)

    # Search APIs -------------------------------------------------------
    def semantic_search(self, query: str, top_k: int = 10, filters: dict | None = None) -> list[SearchHit]:
        return self.vectors.search(query, top_k=top_k, filters=filters)

    # alias - vector search is the same backend
    vector_search = semantic_search

    def graph_search(self, term: str, depth: int = 2) -> dict:
        matches = self.graph.search(term)
        related = {m: self.graph.related(m, depth=depth) for m in matches[:10]}
        return {"matches": matches, "related": related}

    def proposal_search(self, query: str, top_k: int = 10) -> list[SearchHit]:
        return self.semantic_search(query, top_k=top_k, filters={"type": "Proposal"})

    def case_study_search(self, query: str, top_k: int = 10) -> list[SearchHit]:
        return self.semantic_search(query, top_k=top_k, filters={"type": "Case Study"})

    def get(self, artifact_id: str) -> Artifact | None:
        return self._artifacts.get(artifact_id)

    @property
    def size(self) -> int:
        return len(self._artifacts)
