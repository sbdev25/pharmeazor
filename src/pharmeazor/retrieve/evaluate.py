"""Top-k retrieval check: is a reference passage among the top k BM25 results?"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

from pharmeazor.retrieve.bm25 import Bm25Index, load_passages


def evaluate(
    questions_path: str,
    passages_path: str,
    k: int = 3,
    use_drug_filter: bool = False,
    index: Bm25Index | None = None,
) -> list[dict]:
    """Score annotated questions. With use_drug_filter, restrict to the question's `drugs`.

    The `drugs` field comes from the annotation, so a filtered run is an oracle
    (upper bound), not what a real system would know.
    """
    if index is None:
        index = Bm25Index(load_passages(passages_path))
    rows: list[dict] = []
    for line in Path(questions_path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        q = json.loads(line)
        if q.get("annotation_status") != "annotated":
            continue
        refs = q.get("reference_passage") or []
        if isinstance(refs, str):
            refs = [refs]
        drugs = (q.get("drugs") or []) if use_drug_filter else []
        top_ids = [p["passage_id"] for p, _ in index.top_k(q["question"], k, drugs)]
        rows.append(
            {
                "id": q["id"],
                "source": q.get("reference_source"),
                "n_refs": len(refs),
                "hit": any(i in set(refs) for i in top_ids),
                "filtered": bool(drugs),
                "top": top_ids,
            }
        )
    return rows


def summarize(rows: list[dict]) -> dict[str, tuple[int, int]]:
    out: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for r in rows:
        for key in (str(r["source"]), "ALL"):
            out[key][0] += int(r["hit"])
            out[key][1] += 1
    return {k: (v[0], v[1]) for k, v in out.items()}


def _print(results: list[dict]) -> None:
    for r in results:
        print(r["id"], r["source"], "refs:", r["n_refs"], "hit:", r["hit"], r["top"])
    for key, (hits, total) in sorted(summarize(results).items()):
        print(f"top-3 [{key}]: {hits}/{total}")


if __name__ == "__main__":
    qpath = sys.argv[1] if len(sys.argv) > 1 else "eval/questions.jsonl"
    ppath = sys.argv[2] if len(sys.argv) > 2 else "data/cache/passages.jsonl"
    shared_index = Bm25Index(load_passages(ppath))
    base = evaluate(qpath, ppath, index=shared_index)
    filt = evaluate(qpath, ppath, use_drug_filter=True, index=shared_index)
    print("== no filter (baseline)")
    _print(base)
    print("== drug filter (oracle: the question's drugs field)")
    _print(filt)
    print("filter applied on", sum(r["filtered"] for r in filt), "of", len(filt), "questions")
    print("== before -> after")
    for b, f in zip(base, filt, strict=True):
        print(b["id"], b["hit"], "->", f["hit"])
