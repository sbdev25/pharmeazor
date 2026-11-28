"""BM25 behind the Retriever interface.

`category` uses CATEGORY_SCOPE from retrieve.evaluate. A category that is not in
that mapping gives no restriction. DailyMed passages have section=None, so a
category scope never selects them.
"""

from __future__ import annotations

from pathlib import Path

from pharmeazor.retrieve.base import Hit
from pharmeazor.retrieve.bm25 import Bm25Index, load_passages
from pharmeazor.retrieve.evaluate import CATEGORY_SCOPE


class Bm25Retriever:
    name = "bm25"

    def __init__(self, passages: list[dict]):
        self._index = Bm25Index(passages)

    @classmethod
    def from_file(cls, path: str | Path) -> Bm25Retriever:
        return cls(load_passages(path))

    def search(
        self,
        query: str,
        k: int = 3,
        *,
        drug: str | None = None,
        category: str | None = None,
    ) -> list[Hit]:
        drugs = [drug] if drug else []
        scope = CATEGORY_SCOPE.get(category, []) if category else []
        rows = self._index.top_k(query, k, drugs, scope)
        return [
            Hit(
                passage_id=p["passage_id"],
                doc_id=p["doc_id"],
                page=p.get("page"),
                score=score,
                text=p["text"],
            )
            for p, score in rows
        ]
