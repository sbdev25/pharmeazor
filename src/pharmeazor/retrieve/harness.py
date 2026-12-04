"""Hit@k harness for any Retriever (contract section 8).

Every figure is printed as "X of n" with the set type and a column saying
whether an oracle filter (drug or category taken from the annotation) was used.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from pharmeazor.retrieve.base import Retriever

# A detector maps a raw question to (drug, category); either may be None.
Detector = Callable[[str], tuple[str | None, str | None]]

MODES = ("no_filter", "detected", "oracle_drug", "oracle_category", "oracle_both")
ORACLE_MODES = {"oracle_drug", "oracle_category", "oracle_both"}
FEW_REFS = 4  # questions with more references than this are easy to hit


@dataclass
class Row:
    qid: str
    n_refs: int
    hit1: bool
    hitk: bool
    drug: str | None
    category: str | None
    multi_drug: bool


def load_annotated(path: str | Path) -> list[dict]:
    out: list[dict] = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        q = json.loads(line)
        if q.get("annotation_status") == "annotated":
            out.append(q)
    return out


def count_questions(path: str | Path) -> int:
    """Number of non-blank lines in a questions file (annotated or not)."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return sum(1 for line in lines if line.strip())


def _refs(q: dict) -> set[str]:
    refs = q.get("reference_passage") or []
    if isinstance(refs, str):
        refs = [refs]
    return set(refs)


def run_mode(
    retriever: Retriever,
    questions: list[dict],
    mode: str,
    k: int = 3,
    detector: Detector | None = None,
) -> list[Row]:
    if mode not in MODES:
        raise ValueError(f"unknown mode: {mode}")
    if mode == "detected" and detector is None:
        raise ValueError("mode 'detected' needs a detector")
    rows: list[Row] = []
    for q in questions:
        refs = _refs(q)
        drugs = q.get("drugs") or []
        multi = len(drugs) > 1
        drug: str | None = None
        category: str | None = None
        if mode in ("oracle_drug", "oracle_both") and len(drugs) == 1:
            drug = drugs[0]
        if mode in ("oracle_category", "oracle_both"):
            category = q.get("category")
        if mode == "detected":
            assert detector is not None
            drug, category = detector(q["question"])
        hits = retriever.search(q["question"], k, drug=drug, category=category)
        ids = [h.passage_id for h in hits]
        rows.append(
            Row(
                qid=q["id"],
                n_refs=len(refs),
                hit1=bool(ids) and ids[0] in refs,
                hitk=any(i in refs for i in ids),
                drug=drug,
                category=category,
                multi_drug=multi,
            )
        )
    return rows


def format_table(
    retriever_name: str,
    results: dict[str, list[Row]],
    set_type: str,
    k: int = 3,
) -> list[str]:
    lines = [
        "retriever | mode | oracle filter used | set type | n | "
        f"top-1 | top-{k} | top-{k} on <= {FEW_REFS} refs",
    ]
    for mode, rows in results.items():
        n = len(rows)
        few = [r for r in rows if r.n_refs <= FEW_REFS]
        oracle = "yes" if mode in ORACLE_MODES else "no"
        label = "oracle-assisted" if mode in ORACLE_MODES else set_type
        lines.append(
            f"{retriever_name} | {mode} | {oracle} | {label} | {n} | "
            f"{sum(r.hit1 for r in rows)} of {n} | "
            f"{sum(r.hitk for r in rows)} of {n} | "
            f"{sum(r.hitk for r in few)} of {len(few)}"
        )
    return lines


def format_per_question(results: dict[str, list[Row]]) -> list[str]:
    modes = list(results)
    lines = ["== per question (hit@k per mode: " + ", ".join(modes) + ")"]
    first = results[modes[0]]
    for i, row in enumerate(first):
        flags = [int(results[m][i].hitk) for m in modes]
        note = " multi-drug: not drug-filtered" if row.multi_drug else ""
        lines.append(f"{row.qid} refs={row.n_refs} {flags}{note}")
    return lines


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Hit@k for the BM25 retriever")
    ap.add_argument("--questions", default="eval/questions.jsonl")
    ap.add_argument("--passages", default="data/cache/passages.jsonl")
    ap.add_argument("--set-type", default="development")
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--detected", action="store_true")
    ap.add_argument("--dictionary", default="configs/drug_dictionary.csv")
    ap.add_argument("--pilot", default="configs/pilot_set.csv")
    args = ap.parse_args(argv)

    from pharmeazor.retrieve.bm25_retriever import Bm25Retriever

    retriever = Bm25Retriever.from_file(args.passages)
    questions = load_annotated(args.questions)
    total = count_questions(args.questions)
    print(
        f"questions file {args.questions}: {total} lines, {len(questions)} annotated "
        f"(used), {total - len(questions)} not annotated (not used)"
    )
    modes = ["no_filter", "oracle_drug", "oracle_category", "oracle_both"]
    detector = None
    if args.detected:
        from pharmeazor.retrieve.detected import Detector, load_known, load_matcher

        detector = Detector(load_matcher(args.dictionary), load_known(args.pilot))
        modes.insert(1, "detected")
    results = {m: run_mode(retriever, questions, m, args.k, detector) for m in modes}
    for line in format_table(retriever.name, results, args.set_type, args.k):
        print(line)
    for line in format_per_question(results):
        print(line)
    if detector is not None:
        print(
            f"detected: ran without a drug filter on {detector.n_unfiltered} of "
            f"{detector.n_calls} questions (none or 2+ clean drugs)"
        )


if __name__ == "__main__":
    main()
