# src/pharmeazor/retrieve/embed.py
"""Embedding retrieval over PRECOMPUTED vectors (numpy only, no model at run time).

Passage and question vectors are encoded elsewhere (Colab) with a local model and
saved as .npy files. Vectors are L2-normalised, so cosine similarity is a dot product.
Only questions that were already encoded can be searched.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from pharmeazor.retrieve.bm25 import in_scope, load_passages, matches_drug
from pharmeazor.retrieve.evaluate import CATEGORY_SCOPE


@dataclass(frozen=True)
class Hit:
    passage_id: str
    doc_id: str
    page: int | None
    score: float
    text: str


class EmbeddingIndex:
    """Cosine top-k over precomputed passage vectors."""

    def __init__(
        self,
        passages: list[dict],
        vectors: np.ndarray,
        query_vectors: dict[str, np.ndarray],
        name: str = "multilingual-e5-small",
    ):
        if vectors.shape[0] != len(passages):
            raise ValueError(f"{vectors.shape[0]} vectors for {len(passages)} passages")
        self.passages = passages
        self.vectors = vectors
        self.query_vectors = query_vectors
        self.name = name

    @classmethod
    def from_files(
        cls,
        passages_path: str | Path,
        vectors_path: str | Path,
        passage_ids_path: str | Path,
        query_vectors_path: str | Path,
        query_ids_path: str | Path,
        questions_path: str | Path,
        meta_path: str | Path | None = None,
        name: str = "multilingual-e5-small",
    ) -> EmbeddingIndex:
        """Load everything and check that vectors match passages and questions."""
        passages = load_passages(passages_path)
        ids = json.loads(Path(passage_ids_path).read_text(encoding="utf-8"))
        if ids != [p["passage_id"] for p in passages]:
            raise ValueError("passage ids of the vectors do not match the passages file")
        if meta_path is not None:
            meta = json.loads(Path(meta_path).read_text(encoding="utf-8"))
            sha = hashlib.sha256(Path(passages_path).read_bytes()).hexdigest()
            if meta.get("passages_sha256") != sha:
                raise ValueError("passages file SHA-256 differs from the one in the meta file")
        qvecs = np.load(query_vectors_path)
        qids = json.loads(Path(query_ids_path).read_text(encoding="utf-8"))
        if qvecs.shape[0] != len(qids):
            raise ValueError("query vectors and query ids differ in length")
        by_id = {qid: qvecs[i] for i, qid in enumerate(qids)}
        query_vectors: dict[str, np.ndarray] = dict(by_id)
        for line in Path(questions_path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                q = json.loads(line)
                if q["id"] in by_id:
                    query_vectors[q["question"]] = by_id[q["id"]]
        return cls(passages, np.load(vectors_path), query_vectors, name)

    def search(
        self,
        query: str,
        k: int = 3,
        *,
        drug: str | None = None,
        category: str | None = None,
    ) -> list[Hit]:
        """`query` is a question id or the exact question text that was encoded."""
        qvec = self.query_vectors.get(query)
        if qvec is None:
            raise KeyError(f"no precomputed vector for query: {query[:60]!r}")
        drugs = [drug] if drug else []
        scope = CATEGORY_SCOPE.get(category, []) if category else []
        scores = self.vectors @ qvec
        candidates = [
            i
            for i, p in enumerate(self.passages)
            if (not drugs or matches_drug(p, drugs)) and (not scope or in_scope(p, scope))
        ]
        order = sorted(candidates, key=lambda i: scores[i], reverse=True)[:k]
        return [
            Hit(
                passage_id=self.passages[i]["passage_id"],
                doc_id=self.passages[i]["doc_id"],
                page=self.passages[i].get("page"),
                score=float(scores[i]),
                text=self.passages[i]["text"],
            )
            for i in order
        ]
