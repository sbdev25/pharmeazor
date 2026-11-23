"""Top-k retrieval check: is a reference passage among the top k BM25 results?"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

from pharmeazor.retrieve.bm25 import Bm25Index, load_passages


def evaluate(questions_path: str, passages_path: str, k: int = 3) -> list[dict]:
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
        top_ids = [p["passage_id"] for p, _ in index.top_k(q["question"], k)]
        rows.append(
            {
                "id": q["id"],
                "source": q.get("reference_source"),
                "n_refs": len(refs),
                "hit": any(i in set(refs) for i in top_ids),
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


if __name__ == "__main__":
    qpath = sys.argv[1] if len(sys.argv) > 1 else "eval/questions.jsonl"
    ppath = sys.argv[2] if len(sys.argv) > 2 else "data/cache/passages.jsonl"
    results = evaluate(qpath, ppath)
    for r in results:
        print(r["id"], r["source"], "refs:", r["n_refs"], "hit:", r["hit"], r["top"])
    for key, (hits, total) in sorted(summarize(results).items()):
        print(f"top-3 [{key}]: {hits}/{total}")
