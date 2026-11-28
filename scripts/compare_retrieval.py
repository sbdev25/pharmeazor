# scripts/compare_retrieval.py
"""Compare BM25, embeddings and hybrid (RRF) on the annotated questions.

Same metric as evaluate.py: a reference passage is among the top 3.
Embeddings use PRECOMPUTED query vectors (questions encoded on Colab).
The drug filter and category scope are oracles (taken from the annotation).

Usage (from the repo root):
  PYTHONPATH=src python scripts/compare_retrieval.py /tmp/questions_33.jsonl
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from pharmeazor.retrieve.bm25 import Bm25Index, in_scope, matches_drug
from pharmeazor.retrieve.embed import EmbeddingIndex
from pharmeazor.retrieve.evaluate import CATEGORY_SCOPE, MODES, K, pool_size

RRF_C = 60
TAG = "multilingual-e5-small_2026-11-27"
METHODS = ("bm25", "embeddings", "hybrid")
MISSPELLED = ("q24", "q25")
CROSS_LANGUAGE = ("q27", "q32")


def rrf(rankings: list[list[str]], c: int = RRF_C) -> list[str]:
    """Reciprocal rank fusion of several rankings (lists of passage ids, best first)."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, pid in enumerate(ranking, start=1):
            scores[pid] = scores.get(pid, 0.0) + 1.0 / (c + rank)
    return sorted(scores, key=lambda pid: scores[pid], reverse=True)


def embedding_ranking(idx: EmbeddingIndex, qid: str, drugs: list[str], scope: list) -> list[str]:
    """All candidate passage ids after the filters, best cosine first."""
    scores = idx.vectors @ idx.query_vectors[qid]
    cands = [
        i
        for i, p in enumerate(idx.passages)
        if (not drugs or matches_drug(p, drugs)) and (not scope or in_scope(p, scope))
    ]
    cands.sort(key=lambda i: scores[i], reverse=True)
    return [idx.passages[i]["passage_id"] for i in cands]


def bm25_ranking(bm25: Bm25Index, question: str, drugs: list[str], scope: list) -> list[str]:
    hits = bm25.top_k(question, len(bm25.passages), drugs, scope)
    return [p["passage_id"] for p, _ in hits]


def load_annotated(path: str) -> list[dict]:
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            q = json.loads(line)
            if q.get("annotation_status") == "annotated":
                out.append(q)
    return out


def run(questions: list[dict], idx: EmbeddingIndex) -> list[dict]:
    """One row per (mode, question): pool and hit for each method."""
    bm25 = Bm25Index(idx.passages)
    rows: list[dict] = []
    for label, use_drug, use_scope in MODES:
        for q in questions:
            refs = q.get("reference_passage") or []
            if isinstance(refs, str):
                refs = [refs]
            drugs = (q.get("drugs") or []) if use_drug else []
            scope = CATEGORY_SCOPE.get(q.get("category"), []) if use_scope else []
            ranked_bm25 = bm25_ranking(bm25, q["question"], drugs, scope)
            ranked_emb = embedding_ranking(idx, q["id"], drugs, scope)
            tops = {
                "bm25": ranked_bm25[:K],
                "embeddings": ranked_emb[:K],
                "hybrid": rrf([ranked_bm25, ranked_emb])[:K],
            }
            rows.append(
                {
                    "mode": label,
                    "id": q["id"],
                    "source": q.get("reference_source"),
                    "pool": pool_size(idx.passages, drugs, scope),
                    "hits": {m: any(pid in set(refs) for pid in tops[m]) for m in METHODS},
                }
            )
    return rows


def _mark(hit: bool) -> str:
    return "hit" if hit else "-"


def print_report(rows: list[dict]) -> None:
    n = len({r["id"] for r in rows})
    print(f"## Summary (top-{K}, n = {n} annotated questions, development set)\n")
    print("| Mode | Type | BM25 | Embeddings | Hybrid (RRF) |")
    print("|---|---|---|---|---|")
    for label, _, _ in MODES:
        mode_rows = [r for r in rows if r["mode"] == label]
        kind = "realistic" if label.startswith("no filter") else "oracle"
        cells = []
        for m in METHODS:
            hits = sum(r["hits"][m] for r in mode_rows)
            nontriv = sum(r["hits"][m] and r["pool"] > K for r in mode_rows)
            cells.append(f"{hits} of {len(mode_rows)} ({nontriv} non-trivial)")
        print(f"| {label} | {kind} | " + " | ".join(cells) + " |")
    for label, _, _ in MODES:
        print(f"\n## Per question: {label}\n")
        print("| id | source | pool | BM25 | Embeddings | Hybrid |")
        print("|---|---|---|---|---|---|")
        for r in (x for x in rows if x["mode"] == label):
            marks = " | ".join(_mark(r["hits"][m]) for m in METHODS)
            print(f"| {r['id']} | {r['source']} | {r['pool']} | {marks} |")
    for title, ids in (("Misspellings", MISSPELLED), ("Cross-language", CROSS_LANGUAGE)):
        print(f"\n## {title} ({', '.join(ids)}), all modes\n")
        print("| id | mode | pool | BM25 | Embeddings | Hybrid |")
        print("|---|---|---|---|---|---|")
        for r in (x for x in rows if x["id"] in ids):
            marks = " | ".join(_mark(r["hits"][m]) for m in METHODS)
            print(f"| {r['id']} | {r['mode']} | {r['pool']} | {marks} |")


if __name__ == "__main__":
    qpath = sys.argv[1]
    cache = Path("data/cache")
    index = EmbeddingIndex.from_files(
        passages_path=cache / "passages.jsonl",
        vectors_path=cache / f"passages_{TAG}.npy",
        passage_ids_path=cache / f"passage_ids_{TAG}.json",
        query_vectors_path=cache / f"questions_{TAG}.npy",
        query_ids_path=cache / f"question_ids_{TAG}.json",
        questions_path=qpath,
        meta_path=cache / f"meta_{TAG}.json",
    )
    print_report(run(load_annotated(qpath), index))
