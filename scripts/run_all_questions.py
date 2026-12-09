"""One-click runner: answer chain on every question of eval/questions.jsonl.

Development set. Cache-only by default (API key blanked: no network call).
Usage: python scripts/run_all_questions.py [--live] [--out path.md]
--live uses GROQ_API_KEY and may spend quota (30 req/min, 1000/day).
"""

from __future__ import annotations

import argparse
import json
import os
from collections import Counter
from pathlib import Path

EXPECTED_STATUS = {
    "answer_with_citation": "answered",
    "refuse_out_of_scope": "refused",
}


def load_questions(path: str) -> list[dict]:
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def evaluate(q: dict, result) -> dict:
    refs = set(q.get("reference_passage") or [])
    annotated = q.get("annotation_status") == "annotated" and bool(refs)
    return {
        "id": q["id"],
        "behavior": q.get("expected_behavior", ""),
        "status": result.status,
        "ref_in_top3": (
            bool(refs & set(result.hits))
            if annotated and not (result.status == "error" and not result.hits)
            else None
        ),
        "behavior_ok": (
            result.status == EXPECTED_STATUS[q["expected_behavior"]]
            if q.get("expected_behavior") in EXPECTED_STATUS and result.status != "error"
            else None
        ),
        "number_blocked": bool(result.unsupported_numbers),
        "reason": result.reason[:60],
    }


def summarize(rows: list[dict]) -> list[str]:
    n = len(rows)
    status = Counter(r["status"] for r in rows)
    ref = [r["ref_in_top3"] for r in rows if r["ref_in_top3"] is not None]
    beh = [r["behavior_ok"] for r in rows if r["behavior_ok"] is not None]
    return [
        f"Set: development (n={n} questions). Not held-out.",
        "Status: " + ", ".join(f"{k} {v}" for k, v in sorted(status.items())),
        (
            "Reference passage in retrieved top-3 "
            f"(detected drug+category filter, no LLM needed): {sum(ref)} of {len(ref)} annotated"
        ),
        f"Expected status reached (answer/refuse only): {sum(beh)} of {len(beh)}",
        f"Blocked by number check: {sum(r['number_blocked'] for r in rows)} of {n}",
        f"Not scored (error / not cached): {sum(r['status'] == 'error' for r in rows)} of {n}",
    ]


def to_table(rows: list[dict]) -> list[str]:
    out = [
        "| id | expected | status | ref top3 | number blocked | reason |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        out.append(
            f"| {r['id']} | {r['behavior']} | {r['status']} | {r['ref_in_top3']} "
            f"| {r['number_blocked']} | {r['reason']} |"
        )
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    if not args.live:
        os.environ["GROQ_API_KEY"] = ""

    from pharmeazor.answer.chain import ChainResult, run_chain
    from pharmeazor.llm.client import GroqClient
    from pharmeazor.retrieve.bm25_retriever import Bm25Retriever
    from pharmeazor.retrieve.detected import Detector, load_known, load_matcher

    retriever = Bm25Retriever.from_file("data/cache/passages.jsonl")
    detector = Detector(
        load_matcher("configs/drug_dictionary.csv"), load_known("configs/pilot_set.csv")
    )
    if not args.live:
        os.environ["GROQ_API_KEY"] = ""  # empty key blocks the .env fallback
    llm = GroqClient()
    rows = []
    for q in load_questions("eval/questions.jsonl"):
        try:
            result = run_chain(q["question"], retriever, detector, llm)
        except Exception as exc:  # noqa: BLE001 - one bad question must not stop the run
            drug, category = detector(q["question"])
            try:
                hits = (
                    []
                    if category == "out_of_scope"
                    else [
                        h.passage_id
                        for h in retriever.search(q["question"], 3, drug=drug, category=category)
                    ]
                )
            except Exception:  # noqa: BLE001
                hits = []
            result = ChainResult(
                question=q["question"],
                status="error",
                reason=f"not_cached/error: {exc}",
                drug=drug,
                category=category,
                hits=hits,
            )
        rows.append(evaluate(q, result))
    lines = summarize(rows) + [""] + to_table(rows)
    lines.append("")
    lines.append(f"Mode: {'LIVE' if args.live else 'cache-only'} | calls: {llm.cache.stats()}")
    text = "\n".join(lines)
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
