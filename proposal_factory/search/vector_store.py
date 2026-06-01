"""In-memory vector store with cosine similarity search and disk persistence."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .embeddings import embed


@dataclass
class SearchHit:
    id: str
    score: float
    metadata: dict


class VectorStore:
    def __init__(self, dim: int | None = None) -> None:
        self._ids: list[str] = []
        self._vectors: list[np.ndarray] = []
        self._meta: dict[str, dict] = {}
        self._matrix: np.ndarray | None = None

    def add(self, id: str, text: str, metadata: dict | None = None) -> None:
        if id in self._meta:
            return
        self._ids.append(id)
        self._vectors.append(embed(text))
        self._meta[id] = metadata or {}
        self._matrix = None

    def _ensure_matrix(self) -> None:
        if self._matrix is None and self._vectors:
            self._matrix = np.vstack(self._vectors)

    def search(self, query: str, top_k: int = 10, filters: dict | None = None) -> list[SearchHit]:
        if not self._vectors:
            return []
        self._ensure_matrix()
        q = embed(query)
        scores = self._matrix @ q  # vectors are L2-normalised -> cosine
        order = np.argsort(-scores)
        hits: list[SearchHit] = []
        for idx in order:
            id_ = self._ids[idx]
            meta = self._meta[id_]
            if filters and not all(meta.get(k) == v for k, v in filters.items()):
                continue
            hits.append(SearchHit(id=id_, score=float(scores[idx]), metadata=meta))
            if len(hits) >= top_k:
                break
        return hits

    def __len__(self) -> int:
        return len(self._ids)

    # Persistence -------------------------------------------------------
    def save(self, path: Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            path.with_suffix(".npz"),
            vectors=np.vstack(self._vectors) if self._vectors else np.zeros((0, 1)),
            ids=np.array(self._ids, dtype=object),
        )
        path.with_suffix(".meta.json").write_text(json.dumps(self._meta))

    def load(self, path: Path) -> None:
        path = Path(path)
        npz = path.with_suffix(".npz")
        meta = path.with_suffix(".meta.json")
        if not npz.exists():
            return
        data = np.load(npz, allow_pickle=True)
        self._ids = list(data["ids"])
        self._vectors = [v for v in data["vectors"]]
        self._matrix = None
        if meta.exists():
            self._meta = json.loads(meta.read_text())
