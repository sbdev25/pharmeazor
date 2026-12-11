"""Evaluate the relevance filter against the hand labels.

Run from the repository root:
    PYTHONPATH=src python scripts/eval_relevance.py
Reads eval/relevance_labels.csv and data/manual/manifest_pharmnet.csv, prints the
results and writes docs/report/relevance_results.md.
"""

from __future__ import annotations

import csv
import re
from collections import Counter
from pathlib import Path

import pymupdf

from pharmeazor.convert.pdf import ScannedPdfError, convert_pdf, split_pages
from pharmeazor.convert.relevance import (
    NOT_RELEVANT,
    RELEVANT,
    UNREADABLE,
    classify_page,
    evaluate,
)

LABELS = Path("eval/relevance_labels.csv")
MANIFEST = Path("data/manual/manifest_pharmnet.csv")
REPORT = Path("docs/report/relevance_results.md")


def page_texts(path: Path) -> tuple[dict[int, str], str]:
    """Page texts of one PDF and where they came from."""
    try:
        return split_pages(convert_pdf(path)), "convert_pdf"
    except ScannedPdfError:
        doc = pymupdf.open(path)
        pages = {i: page.get_text() for i, page in enumerate(doc, 1)}
        return pages, "embedded text layer of a scan (no OCR)"


def pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def main() -> None:
    files = {}
    with MANIFEST.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            match = re.search(r"sha256 ([0-9a-f]{12})", row["notes"])
            files[match.group(1)] = Path(row["file_path"])
    with LABELS.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    cache: dict[Path, tuple[dict[int, str], str]] = {}
    pairs, errors, sources = [], [], Counter()
    for row in rows:
        path = files[row["file_sha256_prefix"]]
        if path not in cache:
            cache[path] = page_texts(path)
        pages, source = cache[path]
        decision = classify_page(pages.get(int(row["page_no"]), ""))
        pairs.append((row["label"], decision.label))
        sources[source] += 1
        if decision.label != row["label"]:
            errors.append((row["page_id"], row["label"], decision))

    scores = evaluate(pairs)
    base = evaluate([(gold, RELEVANT) for gold, _ in pairs])
    gold = Counter(g for g, _ in pairs)
    negatives = scores["tn"] + scores["fp"]

    lines = [
        "# Relevance filter: results",
        "",
        (
            f"Hand labels: {len(rows)} pages from {len(cache)} Pharm'Net documents "
            f"(relevant {gold[RELEVANT]}, not relevant {gold[NOT_RELEVANT]}, "
            f"unreadable {gold[UNREADABLE]})."
        ),
        "",
        "| | TP | FP | FN | TN | Precision | Recall |",
        "|---|---|---|---|---|---|---|",
        (
            f"| Filter | {scores['tp']} | {scores['fp']} | {scores['fn']} | "
            f"{scores['tn']} | {pct(scores['precision'])} | {pct(scores['recall'])} |"
        ),
        (
            f"| Baseline (everything relevant) | {base['tp']} | {base['fp']} | "
            f"{base['fn']} | {base['tn']} | {pct(base['precision'])} | "
            f"{pct(base['recall'])} |"
        ),
        "",
        f"Not relevant pages found by the filter: {scores['tn']} of {negatives}.",
        f"Excluded as unreadable: {scores['excluded']}.",
        "Text source per page: "
        + ", ".join(f"{name}: {count}" for name, count in sources.items())
        + ".",
        "",
        "## Limits",
        "",
        "- One annotator, 64 pages, one source (Pharm'Net), 10 documents.",
        (
            f"- Only {gold[NOT_RELEVANT]} not relevant pages exist in the sample, "
            "so precision and recall are close to the trivial baseline and say "
            "little."
        ),
        (
            "- The length threshold was chosen after seeing these labels: the "
            "result is in-sample, not a held-out test."
        ),
        "- Scan pages use the text layer embedded in the PDF; OCR was not tested.",
        "",
        "## Disagreements with the hand labels",
        "",
    ]
    if errors:
        lines += [
            f"- {pid}: hand label '{label}', filter '{d.label}' ({d.reason})"
            for pid, label, d in errors
        ]
    else:
        lines.append("None.")
    text = "\n".join(lines) + "\n"
    print(text)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
