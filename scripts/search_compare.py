"""Build local vectors, or show BM25, embeddings and hybrid results for a question."""

from __future__ import annotations

import argparse

from pharmeazor.answer.local_embed import build_vectors, load_index, load_model
from pharmeazor.retrieve.bm25_retriever import Bm25Retriever
from pharmeazor.retrieve.hybrid import HybridRetriever


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--question")
    parser.add_argument("--passages", default="data/cache/passages.jsonl")
    parser.add_argument("--cache", default="data/cache")
    args = parser.parse_args()
    model = load_model()
    if args.build:
        print("vectors built:", build_vectors(args.passages, args.cache, model))
    if not args.question:
        return
    bm25 = Bm25Retriever.from_file(args.passages)
    embeddings = load_index(args.passages, args.cache, model)
    hybrid = HybridRetriever([bm25, embeddings])
    for label, retriever in (("BM25", bm25), ("EMBEDDINGS", embeddings), ("HYBRID", hybrid)):
        print(f"\n===== {label}")
        for hit in retriever.search(args.question, k=3):
            print(f"{hit.doc_id} page={hit.page} {hit.passage_id} score={hit.score:.3f}")
            print("   ", " ".join(hit.text.split())[:200])


if __name__ == "__main__":
    main()
