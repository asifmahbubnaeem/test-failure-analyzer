"""Find resolved failures that look like a new one.

Keyword retriever: a signature is split into parts (failing tests, server errors, app exceptions,
awaited locators, error messages and their words, rerun outcome, changed files). Each part is
compared on its own by Jaccard similarity, and the parts are combined in a weighted mean. Weights
reflect what tells failures apart: failing tests, server error patterns and app exceptions say
more than which files a run happened to change.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Protocol

from tfa.history import Record
from tfa.signature import Signature

# How much each part of a signature counts. Each part is compared on its own and the results are
# combined, so a run that fails 15 tests does not let its test list drown out everything else.
WEIGHTS = {
    "test": 3.0,
    "server": 3.0,
    "exception": 3.0,
    "locator": 2.0,
    "error": 2.0,
    "word": 1.0,
    "rerun": 1.0,
    "file": 1.0,
}
_WORD = re.compile(r"[A-Za-z_][A-Za-z_]{2,}")
_STOP = {"assert", "expected", "got", "exceeded", "timeout", "call", "log", "the", "and", "for", "not", "with"}


def features(sig: Signature) -> dict[str, set[str]]:
    words = {w.lower() for e in sig.errors for w in _WORD.findall(e)} - _STOP
    return {
        "test": set(sig.tests),
        "server": set(sig.server_errors),
        "exception": set(sig.app_exceptions),
        "locator": set(sig.locators),
        "error": set(sig.errors),
        "word": words,
        "rerun": {sig.rerun},
        "file": set(sig.files),
    }


def similarity(a: dict[str, set[str]], b: dict[str, set[str]]) -> float:
    """Weighted mean of each part's Jaccard similarity (shared items / all items), 0 to 1.
    A part empty on both sides says nothing and is skipped; empty on one side only counts as 0,
    so "the app threw exceptions" vs "it threw none" pulls two failures apart."""
    num = den = 0.0
    for part, w in WEIGHTS.items():
        x, y = a.get(part, set()), b.get(part, set())
        if not x and not y:
            continue
        num += w * len(x & y) / len(x | y)
        den += w
    return num / den if den else 0.0


@dataclass(frozen=True)
class Match:
    score: float
    record: Record


class KeywordRetriever:
    name = "keyword"

    def __init__(self, records: list[Record]):
        self.records = records
        self._features = [features(r.signature) for r in records]

    def search(self, sig: Signature, k: int = 3, exclude_scenario: str | None = None) -> list[Match]:
        q = features(sig)
        scored = [Match(similarity(q, f), r) for r, f in zip(self.records, self._features)
                  if r.scenario != exclude_scenario]
        return sorted(scored, key=lambda m: (-m.score, m.record.record_id))[:k]


class Embedder(Protocol):
    def embed(self, texts: list[str], model: str | None = None) -> list[list[float]]: ...


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


class EmbeddingRetriever:
    """Compares meaning rather than exact words: each signature's text becomes a vector from an
    embedding model, and vectors are compared by cosine similarity. nomic-embed-text expects a
    task prefix, "search_document: " for what is stored and "search_query: " for what is looked up.
    At a few dozen records, comparing every vector in plain Python takes milliseconds; a vector
    database starts to pay off only at many thousands."""

    name = "embedding"

    def __init__(self, records: list[Record], embedder: Embedder, model: str = "nomic-embed-text"):
        self.records, self.embedder, self.model = records, embedder, model
        texts = ["search_document: " + r.signature.as_text() for r in records]
        self._vectors = embedder.embed(texts, model) if records else []

    def scores(self, sig: Signature) -> list[float]:
        q = self.embedder.embed(["search_query: " + sig.as_text()], self.model)[0]
        return [cosine(q, v) for v in self._vectors]

    def search(self, sig: Signature, k: int = 3, exclude_scenario: str | None = None) -> list[Match]:
        scored = [Match(s, r) for s, r in zip(self.scores(sig), self.records) if r.scenario != exclude_scenario]
        return sorted(scored, key=lambda m: (-m.score, m.record.record_id))[:k]


class HybridRetriever:
    """Mean of the keyword and embedding scores: exact matches and similar meaning both count."""

    name = "hybrid"

    def __init__(self, keyword: KeywordRetriever, embedding: EmbeddingRetriever):
        self.keyword, self.embedding = keyword, embedding
        self.records = keyword.records

    def search(self, sig: Signature, k: int = 3, exclude_scenario: str | None = None) -> list[Match]:
        q = features(sig)
        kw = [similarity(q, f) for f in self.keyword._features]
        em = self.embedding.scores(sig)
        scored = [Match((a + b) / 2, r) for a, b, r in zip(kw, em, self.records) if r.scenario != exclude_scenario]
        return sorted(scored, key=lambda m: (-m.score, m.record.record_id))[:k]
