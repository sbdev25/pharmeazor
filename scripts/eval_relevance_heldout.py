"""Run the relevance filter on the held-out pages (labels written beforehand).

Run from the repository root:
    PYTHONPATH=src python scripts/eval_relevance_heldout.py
Reads eval/relevance_labels_heldout.csv, writes docs/report/relevance_heldout.md.
The filter is NOT changed after seeing these results.
"""

from __future__ import annotations

import csv
import re
from collections import Counter
from pathlib import Path

from pharmeazor.convert.relevance import NOT_RELEVANT, RELEVANT, UNREADABLE, classify_page, evaluate
from scripts.eval_relevance import page_texts

LABELS = Path("eval/relevance_labels_heldout.csv")
MANIFEST = Path("data/manual/manifest_pharmnet.csv")
REPORT = Path("docs/report/relevance_heldout.md")


def main() -> None:
    files = {}
    with MANIFEST.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            m = re.search(r"sha256 ([0-9a-f]{12})", row["notes"])
            files[m.group(1)] = Path(row["file_path"])
    with LABELS.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if any(r["label"] not in (RELEVANT, NOT_RELEVANT, UNREADABLE) for r in rows):
        raise SystemExit("unlabelled or invalid label found: stop.")

    cache = {}
    pairs, errors = [], []
    for row in rows:
        path = files[row["file_sha256_prefix"]]
        if path not in cache:
            cache[path] = page_texts(path)[0]
        d = classify_page(cache[path].get(int(row["page_no"]), ""))
        pairs.append((row["label"], d.label))
        if d.label != row["label"]:
            errors.append((row["page_id"], row["label"], d))

    s = evaluate(pairs)
    gold = Counter(g for g, _ in pairs)
    lines = [
        "# Relevance filter: held-out check",
        "",
        f"Held-out pages: {len(rows)} (relevant {gold[RELEVANT]}, "
        f"not relevant {gold[NOT_RELEVANT]}, unreadable {gold[UNREADABLE]}).",
        f"Filter kept {s['tp']} of {gold[RELEVANT]} relevant pages "
        f"(recall {s['recall'] * 100:.1f}%).",
        f"Not relevant pages found: {s['tn']} of {s['tn'] + s['fp']}.",
        "",
        "## Limits",
        "",
        "- Labels written before the filter was run; filter and threshold unchanged.",
        "- One annotator, 15 pages, 2 documents (BIOCLAV, BIOPAMOX), one source.",
        "- No not-relevant page in the sample: precision is not measurable here.",
        "- Pages are not independent of the 64 development pages (same documents family).",
        "",
        "## Disagreements with the hand labels",
        "",
    ]
    lines += [f"- {p}: hand '{g}', filter '{d.label}' ({d.reason})" for p, g, d in errors] or [
        "None."
    ]
    text = "\n".join(lines) + "\n"
    print(text)
    REPORT.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
