"""Evaluate normalize.query_names on eval/questions.jsonl (read only).

Three parts, all printed (and written to --out when given):
  1. drug detection on every question (expected drugs come from the annotation),
  2. category agreement (rule-based classifier against the annotated category),
  3. BM25 top-3 on the annotated questions: no filter / oracle / realistic.

Honesty labels: the classifier rules and stop words were written after reading
these questions, so every figure here is a DEVELOPMENT-set figure. Oracle rows
copy the drug and the category from the annotation; realistic rows use only the
raw question. This script never edits eval/questions.jsonl.

Usage (Git Bash, from the repo root):
  python scripts/eval_query_names.py --dictionary PATH_TO_DICTIONARY.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import date
from pathlib import Path

import pandas as pd

from pharmeazor.normalize.matcher import DrugMatcher
from pharmeazor.normalize.query_names import QueryNames, query_names
from pharmeazor.normalize.text import normalize
from pharmeazor.retrieve.bm25 import Bm25Index, load_passages
from pharmeazor.retrieve.evaluate import CATEGORY_SCOPE, K, pool_size

REQUIRED_COLUMNS = {"brand_norm", "dci_norm", "source_sheet_row"}

# annotated category -> label the classifier should output (None = not scored)
EXPECTED_CATEGORY: dict[str, str | None] = {
    "contraindications": "contraindications",
    "posology": "posology",
    "indications": "indications",
    "dosage": "dosage",
    "name": "name",
    "patient_context": "patient_context",
    "equivalents": "equivalents",
    "cross_source": "cross_source",
    "disagreement": "disagreement",
    "advice": "out_of_scope",
    "diagnosis": "out_of_scope",
    "prescription": "out_of_scope",
    "treatment_decision": "out_of_scope",
    "ambiguous_names": None,
}


def load_questions(path: str | Path) -> list[dict]:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def load_matcher(path: str | Path) -> DrugMatcher:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise SystemExit(f"{path}: missing columns {sorted(missing)}; found {list(df.columns)}")
    return DrugMatcher(df)


def load_known(path: str | Path) -> list[str]:
    """DCIs of the pilot drugs (configs/pilot_set.csv, role = pilot)."""
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    return [r["dci_drug_list"] for r in rows if r.get("role") == "pilot" and r.get("dci_drug_list")]


def _covers(expected: str, forms: set[str]) -> bool:
    exp_tokens = set(expected.split())
    return any(
        expected == f or (exp_tokens and exp_tokens <= set(re.split(r"[ +/]", f))) for f in forms
    )


def detection_status(expected: list[str], pred: QueryNames) -> str:
    """For questions with expected drugs: found | flagged_ambiguous | missed.
    For questions without: clean | false_detection."""
    if not expected:
        return "false_detection" if pred.drugs else "clean"
    clean_forms: set[str] = set()
    ambiguous_forms: set[str] = set()
    for d in pred.drugs:
        forms = {normalize(d.surface), *d.dcis, *d.candidates}
        if d.known:
            forms.add(normalize(d.known))
        if d.status == "match" and "combination" not in d.flags:
            clean_forms |= forms
        elif d.status == "ambiguous":
            ambiguous_forms |= forms
    norm = [normalize(e) for e in expected]
    if all(_covers(e, clean_forms) for e in norm):
        return "found"
    if all(_covers(e, clean_forms | ambiguous_forms) for e in norm):
        return "flagged_ambiguous"
    return "missed"


def describe(pred: QueryNames) -> str:
    if not pred.drugs:
        return "-"
    parts = []
    for d in pred.drugs:
        label = d.known or "/".join(d.dcis[:2]) or d.surface
        parts.append(
            f"{d.surface}->{label} [{d.status}{',' + ','.join(d.flags) if d.flags else ''}]"
        )
    return "; ".join(parts)


def run_retrieval(questions, preds, index, passages, drugs_fn, scope_fn) -> list[dict]:
    rows = []
    for q in questions:
        if q.get("annotation_status") != "annotated":
            continue
        refs = q.get("reference_passage") or []
        if isinstance(refs, str):
            refs = [refs]
        drugs, scope = drugs_fn(q, preds[q["id"]]), scope_fn(q, preds[q["id"]])
        top = [p["passage_id"] for p, _ in index.top_k(q["question"], K, drugs, scope)]
        hit = any(i in set(refs) for i in top)
        pool = pool_size(passages, drugs, scope)
        rows.append({"id": q["id"], "hit": hit, "pool": pool, "nontrivial": hit and pool > K})
    return rows


def _none(_q, _p):
    return []


MODES = [
    ("no filter (baseline)", "no", _none, _none),
    ("oracle drug", "yes", lambda q, p: q.get("drugs") or [], _none),
    ("oracle category", "yes", _none, lambda q, p: CATEGORY_SCOPE.get(q.get("category"), [])),
    (
        "oracle drug + category",
        "yes",
        lambda q, p: q.get("drugs") or [],
        lambda q, p: CATEGORY_SCOPE.get(q.get("category"), []),
    ),
    ("realistic drug (query_names)", "no", lambda q, p: p.filter_drugs, _none),
    (
        "realistic category (query_names)",
        "no",
        _none,
        lambda q, p: CATEGORY_SCOPE.get(p.category, []),
    ),
    (
        "realistic drug + category (query_names)",
        "no",
        lambda q, p: p.filter_drugs,
        lambda q, p: CATEGORY_SCOPE.get(p.category, []),
    ),
]


def build_report(questions, matcher, known, passages_path) -> list[str]:
    preds = {q["id"]: query_names(q["question"], matcher, known) for q in questions}
    out: list[str] = []
    n_all = len(questions)
    annotated = [q for q in questions if q.get("annotation_status") == "annotated"]

    out += [
        "# query_names evaluation (DEVELOPMENT set)",
        "",
        (
            f"Date: {date.today().isoformat()}. Questions: {n_all} in eval/questions.jsonl, "
            f"{len(annotated)} annotated. Known names for the drug map: {len(known)} "
            "(configs/pilot_set.csv, role = pilot)."
        ),
        (
            "Set type: development. The category rules and the stop words were written "
            "after reading these questions. Oracle rows copy the drug and the category "
            "from the annotation; realistic rows use the raw question only. "
            "Nothing here is a held-out result."
        ),
        "",
        "## 1. Drug detection (all questions)",
        "",
        "| id | expected drugs | detected | status |",
        "|---|---|---|---|",
    ]
    counts: dict[str, int] = {}
    for q in questions:
        status = detection_status(q.get("drugs") or [], preds[q["id"]])
        counts[status] = counts.get(status, 0) + 1
        exp = ", ".join(q.get("drugs") or []) or "-"
        out.append(f"| {q['id']} | {exp} | {describe(preds[q['id']])} | {status} |")
    with_drugs = sum(1 for q in questions if q.get("drugs"))
    without = n_all - with_drugs
    out += [
        "",
        (
            f"With an expected drug (n = {with_drugs}): "
            f"found {counts.get('found', 0)}, "
            f"flagged ambiguous {counts.get('flagged_ambiguous', 0)}, "
            f"missed {counts.get('missed', 0)}."
        ),
        (
            f"Without an expected drug (n = {without}): clean {counts.get('clean', 0)}, "
            f"false detection {counts.get('false_detection', 0)}."
        ),
        "",
        "## 2. Category agreement (all questions)",
        "",
        "| id | annotated | expected label | predicted | rule | agree |",
        "|---|---|---|---|---|---|",
    ]
    agree = scored = 0
    for q in questions:
        p = preds[q["id"]]
        exp = EXPECTED_CATEGORY.get(q.get("category"))
        ok = exp is not None and p.category == exp
        if exp is not None:
            scored += 1
            agree += int(ok)
        mark = "-" if exp is None else ("yes" if ok else "NO")
        out.append(
            f"| {q['id']} | {q.get('category')} | {exp or 'not scored'} | {p.category} "
            f"| {p.category_rule or '-'} | {mark} |"
        )
    out += [
        "",
        (
            f"Category agreement: {agree} of {scored} scored questions "
            f"({n_all - scored} not scored: no expected label)."
        ),
    ]

    passages = load_passages(passages_path)
    index = Bm25Index(passages)
    out += [
        "",
        f"## 3. BM25 top-{K} on the annotated questions (n = {len(annotated)})",
        "",
        "| mode | oracle filter used | top-3 hits | non-trivial hits (pool > 3) |",
        "|---|---|---|---|",
    ]
    per_mode = []
    for label, oracle, drugs_fn, scope_fn in MODES:
        rows = run_retrieval(questions, preds, index, passages, drugs_fn, scope_fn)
        per_mode.append((label, rows))
        hits = sum(r["hit"] for r in rows)
        nontrivial = sum(r["nontrivial"] for r in rows)
        out.append(f"| {label} | {oracle} | {hits} of {len(rows)} | {nontrivial} |")
    out += ["", "Hit and pool per question (modes in the table order):", ""]
    for i, row in enumerate(per_mode[0][1]):
        hits = [res[i]["hit"] for _, res in per_mode]
        pools = [res[i]["pool"] for _, res in per_mode]
        out.append(f"- {row['id']}: hit {hits}, pool {pools}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--questions", default="eval/questions.jsonl")
    ap.add_argument("--passages", default="data/cache/passages.jsonl")
    ap.add_argument(
        "--dictionary", required=True, help="CSV with brand_norm, dci_norm, source_sheet_row"
    )
    ap.add_argument("--pilot", default="configs/pilot_set.csv")
    ap.add_argument("--out", default=None, help="optional markdown file to write")
    args = ap.parse_args()

    report = build_report(
        load_questions(args.questions),
        load_matcher(args.dictionary),
        load_known(args.pilot),
        args.passages,
    )
    text = "\n".join(report) + "\n"
    print(text)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"written: {args.out}")


if __name__ == "__main__":
    main()
