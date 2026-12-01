"""Draw held-out pages for the relevance filter (no labels, no filter output).

Run from the repository root:
    PYTHONPATH=src python scripts/sample_heldout.py
Reads data/manual/manifest_pharmnet.csv and eval/relevance_labels.csv, excludes
the pages already labelled, draws N pages with a fixed seed and writes
eval/relevance_labels_heldout.csv with an EMPTY label column. Refuses to
overwrite an existing output: a draw is made once, never repeated.
"""

from __future__ import annotations

import csv
import random
import re
from pathlib import Path

import pymupdf

MANIFEST = Path("data/manual/manifest_pharmnet.csv")
LABELS = Path("eval/relevance_labels.csv")
OUT = Path("eval/relevance_labels_heldout.csv")
N_PAGES = 15
SEED = 20261125
COLUMNS = [
    "page_id",
    "source",
    "file_sha256_prefix",
    "page_no",
    "label",
    "note",
    "labelled_at",
]


def draw_heldout(
    page_counts: dict[str, int],
    exclude: set[tuple[str, int]],
    n: int,
    seed: int,
) -> list[tuple[str, int]]:
    """Draw n (sha prefix, 1-based page) pairs not in exclude, reproducibly."""
    pool = sorted(
        (sha, page)
        for sha, count in page_counts.items()
        for page in range(1, count + 1)
        if (sha, page) not in exclude
    )
    if len(pool) < n:
        raise ValueError(f"only {len(pool)} unlabelled pages, need {n}")
    return sorted(random.Random(seed).sample(pool, n))


def main() -> None:
    if OUT.exists():
        raise SystemExit(f"{OUT} already exists: the draw is made once. Stop.")
    files: dict[str, tuple[Path, str]] = {}
    with MANIFEST.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            match = re.search(r"sha256 ([0-9a-f]{12})", row["notes"])
            path = Path(row["file_path"])
            files[match.group(1)] = (path, row["source"])
    with LABELS.open(encoding="utf-8", newline="") as f:
        exclude = {(r["file_sha256_prefix"], int(r["page_no"])) for r in csv.DictReader(f)}
    counts = {sha: pymupdf.open(path).page_count for sha, (path, _) in files.items()}
    for sha, (path, _) in files.items():
        left = counts[sha] - sum(1 for s, _p in exclude if s == sha)
        print(f"{path.name}: {counts[sha]} pages, {left} not yet labelled")

    drawn = draw_heldout(counts, exclude, N_PAGES, SEED)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        for sha, page in drawn:
            path, source = files[sha]
            name = path.stem.split("_")[-1].lower()
            writer.writerow(
                {
                    "page_id": f"{source}-{name}-p{page:02d}",
                    "source": source,
                    "file_sha256_prefix": sha,
                    "page_no": page,
                    "label": "",
                    "note": "",
                    "labelled_at": "",
                }
            )
            print(f"to label: {path.name} page {page}")
    print(f"seed {SEED}, {len(drawn)} pages written to {OUT}")


if __name__ == "__main__":
    main()
