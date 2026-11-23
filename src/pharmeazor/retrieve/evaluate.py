"""Top-k retrieval check: is a reference passage among the top k BM25 results?"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

from pharmeazor.retrieve.bm25 import Bm25Index, Scope, load_passages

# Oracle mapping: the question's category (from the annotation) -> where to look.
# A real system would need a question classifier; this is an upper bound.
CATEGORY_SCOPE: dict[str, Scope] = {
    "contraindications": [("anpp", "contraindications")],
    "posology": [("anpp", "posology")],
    "indications": [("anpp", "indications")],
    "dosage": [("ministry", None)],
    "name": [("ministry", None)],
    "patient_context": [("anpp", "contraindications"), ("anpp", "posology")],
}


def evaluate(
    questions_path: str,
    passages_path: str,
    k: int = 3,
    use_drug_filter: bool = False,
    use_category_scope: bool = False,
    index: Bm25Index | None = None,
) -> list[dict]:
    """Score annotated questions, optionally restricted by the question's drugs/category.

    The `drugs` and `category` fields come from the annotation, so filtered runs
    are oracles (upper bounds), not what a real system would know.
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
        scope = CATEGORY_SCOPE.get(q.get("category"), []) if use_category_scope else []
        top_ids = [p["passage_id"] for p, _ in index.top_k(q["question"], k, drugs, scope)]
        rows.append(
            {
                "id": q["id"],
                "source": q.get("reference_source"),
                "n_refs": len(refs),
                "hit": any(i in set(refs) for i in top_ids),
                "filtered": bool(drugs),
                "scoped": bool(scope),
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


MODES = [
    ("no filter (baseline)", False, False),
    ("drug filter only (oracle)", True, False),
    ("category scope only (oracle)", False, True),
    ("drug filter + category scope (oracle)", True, True),
]


if __name__ == "__main__":
    qpath = sys.argv[1] if len(sys.argv) > 1 else "eval/questions.jsonl"
    ppath = sys.argv[2] if len(sys.argv) > 2 else "data/cache/passages.jsonl"
    shared_index = Bm25Index(load_passages(ppath))
    runs = []
    for label, use_drug, use_scope in MODES:
        res = evaluate(
            qpath,
            ppath,
            use_drug_filter=use_drug,
            use_category_scope=use_scope,
            index=shared_index,
        )
        runs.append((label, res))
        print("==", label)
        _print(res)
    print("== hit per question (modes in the order above)")
    for i, row in enumerate(runs[0][1]):
        print(row["id"], [res[i]["hit"] for _, res in runs])
    print("== summary: top-3 hits")
    for label, res in runs:
        s = summarize(res)
        print(label + ":", ", ".join(f"{key} {s[key][0]}/{s[key][1]}" for key in sorted(s)))
