"""Retrieval tool: one entry point for BM25, embeddings and hybrid.

Wraps pharmeazor.retrieve without changing it. Embeddings use precomputed
vectors, so only questions encoded beforehand can be searched; any other
question raises KeyError. There is no silent fallback to BM25.
"""

from __future__ import annotations

from pathlib import Path

from pharmeazor.retrieve.base import Retriever
from pharmeazor.retrieve.bm25_retriever import Bm25Retriever
from pharmeazor.retrieve.embed import EmbeddingIndex
from pharmeazor.retrieve.hybrid import HybridRetriever

METHODS = ("bm25", "embeddings", "hybrid")
TAG = "multilingual-e5-small_2026-11-27"


def vector_files(cache: str | Path, query_tag: str | None = None) -> dict[str, Path]:
    """Paths of the vector files, keyed by EmbeddingIndex.from_files argument."""
    cache = Path(cache)
    qtag = query_tag or TAG
    return {
        "vectors_path": cache / f"passages_{TAG}.npy",
        "passage_ids_path": cache / f"passage_ids_{TAG}.json",
        "query_vectors_path": cache / f"questions_{qtag}.npy",
        "query_ids_path": cache / f"question_ids_{qtag}.json",
        "meta_path": cache / f"meta_{TAG}.json",
    }


def build_retriever(
    method: str,
    passages: str | Path = "data/cache/passages.jsonl",
    cache: str | Path = "data/cache",
    questions: str | Path = "eval/questions.jsonl",
    query_tag: str | None = None,
) -> Retriever:
    if method not in METHODS:
        raise ValueError(f"unknown method {method!r}; expected one of {METHODS}")
    if method == "bm25":
        return Bm25Retriever.from_file(passages)

    files = vector_files(cache, query_tag)
    missing = [path.name for path in files.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError("missing vector files: " + ", ".join(missing))
    embeddings = EmbeddingIndex.from_files(
        passages_path=passages, questions_path=questions, **files
    )
    if method == "embeddings":
        return embeddings
    return HybridRetriever([Bm25Retriever.from_file(passages), embeddings])
