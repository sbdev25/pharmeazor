# scripts/compare_harness.py
"""One command: Hit@3 for BM25, embeddings and hybrid on the harness (contract section 8).

Modes: no_filter, oracle_drug, oracle_category, oracle_both (always) and detected
(only when a detector is available). Every row shows n and the set type.
Embeddings use PRECOMPUTED query vectors: only questions encoded on Colab can be run.

Usage (repo root):
  PYTHONPATH=src python scripts/compare_harness.py --questions QUESTIONS.jsonl \
      --set-type development
"""

from __future__ import annotations

import argparse
from pathlib import Path

from pharmeazor.retrieve.bm25_retriever import Bm25Retriever
from pharmeazor.retrieve.embed import EmbeddingIndex
from pharmeazor.retrieve.harness import Detector, load_annotated, run_mode
from pharmeazor.retrieve.hybrid import HybridRetriever

TAG = "multilingual-e5-small_2026-11-27"
BASE_MODES = ("no_filter", "oracle_drug", "oracle_category", "oracle_both")


def build_retrievers(passages_path: str, questions_path: str, cache: Path) -> list:
    bm25 = Bm25Retriever.from_file(passages_path)
    emb = EmbeddingIndex.from_files(
        passages_path=passages_path,
        vectors_path=cache / f"passages_{TAG}.npy",
        passage_ids_path=cache / f"passage_ids_{TAG}.json",
        query_vectors_path=cache / f"questions_{TAG}.npy",
        query_ids_path=cache / f"question_ids_{TAG}.json",
        questions_path=questions_path,
        meta_path=cache / f"meta_{TAG}.json",
    )
    return [bm25, emb, HybridRetriever([bm25, emb])]


def print_table(retriever, questions, set_type, k, detector) -> None:
    modes = list(BASE_MODES) + (["detected"] if detector else [])
    for mode in modes:
        rows = run_mode(retriever, questions, mode, k, detector)
        n = len(rows)
        oracle = mode.startswith("oracle")
        label = "oracle-assisted" if oracle else set_type
        print(
            f"{retriever.name} | {mode} | oracle filter: {'yes' if oracle else 'no'} | "
            f"{label} | n={n} | top-1 {sum(r.hit1 for r in rows)} of {n} | "
            f"top-{k} {sum(r.hitk for r in rows)} of {n}"
        )


def main(argv: list[str] | None = None, detector: Detector | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--questions", required=True)
    ap.add_argument("--passages", default="data/cache/passages.jsonl")
    ap.add_argument("--cache", default="data/cache")
    ap.add_argument("--set-type", default="development")
    ap.add_argument("--k", type=int, default=3)
    args = ap.parse_args(argv)
    questions = load_annotated(args.questions)
    if detector is None:
        print("detected mode: SKIPPED (no detector yet; waiting for PR #110 and M1's adapter)")
    for retriever in build_retrievers(args.passages, args.questions, Path(args.cache)):
        print_table(retriever, questions, args.set_type, args.k, detector)


if __name__ == "__main__":
    main()
