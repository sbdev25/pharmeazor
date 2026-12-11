"""Build the base retriever of the orchestrator: bm25, embeddings or hybrid."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from pharmeazor.answer.local_embed import load_index, load_model
from pharmeazor.retrieve.base import Retriever
from pharmeazor.retrieve.bm25_retriever import Bm25Retriever
from pharmeazor.retrieve.hybrid import HybridRetriever

METHODS = ("bm25", "embeddings", "hybrid")


def build_base(
    method: str,
    passages_path: str | Path,
    cache: str | Path = "data/cache",
    loader: Callable = load_model,
) -> Retriever:
    if method not in METHODS:
        raise ValueError(f"unknown method {method!r}; expected one of {METHODS}")
    if method == "bm25":
        return Bm25Retriever.from_file(passages_path)
    embeddings = load_index(passages_path, cache, loader())
    if method == "embeddings":
        return embeddings
    return HybridRetriever([Bm25Retriever.from_file(passages_path), embeddings])
