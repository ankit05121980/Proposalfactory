"""Lightweight, dependency-free embeddings.

Produces deterministic dense vectors using the hashing trick over word and
character n-grams, with sub-linear term weighting. This provides reasonable
semantic-ish similarity for enterprise search without requiring a model or
network access. When a real embedding service is configured it can be swapped
in behind the same :func:`embed` interface.
"""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter

import numpy as np

from ..config import get_settings

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_STOP = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "will",
    "shall", "must", "should", "have", "has", "into", "across", "their", "our",
    "a", "an", "of", "to", "in", "on", "is", "by", "as", "at", "or", "be",
}


def _hash(token: str, dim: int) -> int:
    return int(hashlib.md5(token.encode()).hexdigest(), 16) % dim


def _tokens(text: str) -> list[str]:
    return [t for t in _TOKEN_RE.findall(text.lower()) if t not in _STOP and len(t) > 2]


def embed(text: str, dim: int | None = None) -> np.ndarray:
    dim = dim or get_settings().embedding_dim
    vec = np.zeros(dim, dtype=np.float32)
    toks = _tokens(text)
    if not toks:
        return vec
    counts = Counter(toks)
    # word unigrams + bigrams + char trigrams for some sub-word signal
    for tok, c in counts.items():
        weight = 1.0 + math.log(c)
        vec[_hash(tok, dim)] += weight
        for i in range(len(tok) - 2):
            vec[_hash("c_" + tok[i : i + 3], dim)] += 0.3 * weight
    for i in range(len(toks) - 1):
        vec[_hash(toks[i] + "_" + toks[i + 1], dim)] += 0.5
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec /= norm
    return vec


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0 or nb == 0:
        return 0.0
    return float(np.dot(a, b) / (na * nb))
