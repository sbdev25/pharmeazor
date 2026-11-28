"""Retriever interface shared by BM25, embeddings and hybrid (docs/contract.md section 8)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class Hit:
    passage_id: str
    doc_id: str
    page: int | None
    score: float
    text: str


@runtime_checkable
class Retriever(Protocol):
    name: str

    def search(
        self,
        query: str,
        k: int = 3,
        *,
        drug: str | None = None,
        category: str | None = None,
    ) -> list[Hit]: ...
