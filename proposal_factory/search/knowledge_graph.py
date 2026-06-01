"""A lightweight knowledge graph for entities and their relationships.

Nodes are artifacts, domains, technologies, frameworks and topics; edges link
artifacts to the concepts they mention. Supports neighbourhood queries and
simple path-based discovery without external graph dependencies.
"""

from __future__ import annotations

from collections import defaultdict


class KnowledgeGraph:
    def __init__(self) -> None:
        self._nodes: dict[str, dict] = {}
        self._edges: dict[str, set[str]] = defaultdict(set)

    def add_node(self, node_id: str, **attrs) -> None:
        self._nodes.setdefault(node_id, {}).update(attrs)

    def add_edge(self, a: str, b: str) -> None:
        if a == b:
            return
        self.add_node(a)
        self.add_node(b)
        self._edges[a].add(b)
        self._edges[b].add(a)

    def neighbors(self, node_id: str) -> list[str]:
        return sorted(self._edges.get(node_id, set()))

    def node(self, node_id: str) -> dict | None:
        return self._nodes.get(node_id)

    def related(self, node_id: str, depth: int = 2) -> list[str]:
        seen = {node_id}
        frontier = {node_id}
        for _ in range(depth):
            nxt: set[str] = set()
            for n in frontier:
                nxt |= self._edges.get(n, set())
            frontier = nxt - seen
            seen |= frontier
        seen.discard(node_id)
        return sorted(seen)

    def search(self, term: str, limit: int = 20) -> list[str]:
        term = term.lower()
        out = [n for n in self._nodes if term in n.lower()]
        return sorted(out)[:limit]

    @property
    def node_count(self) -> int:
        return len(self._nodes)

    @property
    def edge_count(self) -> int:
        return sum(len(v) for v in self._edges.values()) // 2

    def index_artifact(self, artifact) -> None:
        """Add an artifact and its concepts to the graph."""

        aid = f"artifact:{artifact.id}"
        self.add_node(aid, type="artifact", title=artifact.title, kind=artifact.type.value)
        self.add_edge(aid, f"domain:{artifact.domain.value}")
        self.add_edge(aid, f"type:{artifact.type.value}")
        for tag in artifact.tags:
            self.add_edge(aid, f"tag:{tag}")
