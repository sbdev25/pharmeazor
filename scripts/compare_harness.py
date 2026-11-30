# scripts/compare_harness.py
"""One command: Hit@3 for BM25, embeddings and hybrid on the harness (contract section 8).

Modes: no_filter, oracle_drug, oracle_category, oracle_both and detected (drug and
category found from the raw question by retrieve/detected.py). Every row shows n and
the set type. The detected rows print how many questions ran without a drug filter.
Embeddings use PRECOMPUTED query vectors: only questions encoded on Colab can be run.

Usage (repo root):
  PYTHONPATH=src python scripts/compare_harness.py --questions QUESTIONS.jsonl \
      --set-type development
"""

from __future__ import annotations

import argparse
from pathlib import Path

from pharmeazor.retrieve.bm25_retriever import Bm25Retriever
from pharmeazor.retrieve.detected import Detector as DrugDetector
from pharmeazor.retrieve.detected import load_known, load_matcher
from pharmeazor.retrieve.embed import EmbeddingIndex
from pharmeazor.retrieve.harness import load_annotated, run_mode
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
    modes = list(BASE_MODES) + (["detected"] if detector is not None else [])
    for mode in modes:
        if mode == "detected":
            detector.n_calls = 0
            detector.n_unfiltered = 0
        rows = run_mode(retriever, questions, mode, k, detector)
        n = len(rows)
        oracle = mode.startswith("oracle")
        label = "oracle-assisted" if oracle else set_type
        print(
            f"{retriever.name} | {mode} | oracle filter: {'yes' if oracle else 'no'} | "
            f"{label} | n={n} | top-1 {sum(r.hit1 for r in rows)} of {n} | "
            f"top-{k} {sum(r.hitk for r in rows)} of {n}"
        )
        if mode == "detected":
            print(
                f"  ran without a drug filter on {detector.n_unfiltered} "
                f"of {detector.n_calls} questions"
            )


def main(argv: list[str] | None = None, detector: DrugDetector | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--questions", required=True)
    ap.add_argument("--passages", default="data/cache/passages.jsonl")
    ap.add_argument("--cache", default="data/cache")
    ap.add_argument("--dictionary", default="configs/drug_dictionary.csv")
    ap.add_argument("--pilot", default="configs/pilot_set.csv")
    ap.add_argument("--set-type", default="development")
    ap.add_argument("--k", type=int, default=3)
    args = ap.parse_args(argv)
    questions = load_annotated(args.questions)
    if detector is None:
        detector = DrugDetector(load_matcher(args.dictionary), load_known(args.pilot))
    for retriever in build_retrievers(args.passages, args.questions, Path(args.cache)):
        print_table(retriever, questions, args.set_type, args.k, detector)


if __name__ == "__main__":
    main()
