# src/pharmeazor/retrieve/hybrid.py
"""Hybrid retrieval: reciprocal rank fusion (RRF) of several Retrievers (contract section 8).

Each retriever is asked for `k_pool` results (not only k), the rankings are fused by
passage_id, and the best k are returned. Filters are passed unchanged to every retriever.
"""

from __future__ import annotations

from pharmeazor.retrieve.base import Hit, Retriever

RRF_C = 60
K_POOL = 50


class HybridRetriever:
    def __init__(self, retrievers: list[Retriever], k_pool: int = K_POOL, c: int = RRF_C):
        if len(retrievers) < 2:
            raise ValueError("a hybrid needs at least two retrievers")
        self.retrievers = retrievers
        self.k_pool = k_pool
        self.c = c
        self.name = "hybrid(" + "+".join(r.name for r in retrievers) + ")"

    def search(
        self,
        query: str,
        k: int = 3,
        *,
        drug: str | None = None,
        category: str | None = None,
    ) -> list[Hit]:
        scores: dict[str, float] = {}
        first_hit: dict[str, Hit] = {}
        for retriever in self.retrievers:
            hits = retriever.search(query, self.k_pool, drug=drug, category=category)
            for rank, hit in enumerate(hits, start=1):
                scores[hit.passage_id] = scores.get(hit.passage_id, 0.0) + 1.0 / (self.c + rank)
                first_hit.setdefault(hit.passage_id, hit)
        order = sorted(scores, key=lambda pid: scores[pid], reverse=True)[:k]
        return [
            Hit(
                passage_id=pid,
                doc_id=first_hit[pid].doc_id,
                page=first_hit[pid].page,
                score=scores[pid],
                text=first_hit[pid].text,
            )
            for pid in order
        ]
