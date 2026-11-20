"""Orchestrator: run collectors over a drug list and ingest every document.

Usage:
    python -m pharmeazor.collect_all --sources fake --drugs-file configs/drug_list.csv

Collectors never touch the database; ingest_document() does. A failing drug
never stops the run. Exit code is 1 if any collection or ingest failed.
"""

from __future__ import annotations

import argparse
import csv
import logging
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from tenacity import Retrying, stop_after_attempt, wait_fixed
from tqdm import tqdm

from pharmeazor.collect import fake
from pharmeazor.collect.base import CollectResult
from pharmeazor.store.db import connect
from pharmeazor.store.ingest import ingest_document

logger = logging.getLogger(__name__)

CollectFn = Callable[[str], CollectResult]

# Only "fake" for now: all real sources are MANUAL (docs/source_audit.md).
# Register a real collector here only after the audit says AUTOMATED.
REGISTRY: dict[str, CollectFn] = {"fake": fake.collect}


@dataclass
class Summary:
    new: int = 0
    duplicate: int = 0
    failed: int = 0
    collect_errors: int = 0

    @property
    def ok(self) -> bool:
        return self.failed == 0 and self.collect_errors == 0


def read_drugs(path: str | Path, column: str = "DCI") -> list[str]:
    """Read drug names from one CSV column, in order, without duplicates."""
    with open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None or column not in reader.fieldnames:
            raise ValueError(f"column {column!r} not found; available: {reader.fieldnames}")
        seen: dict[str, None] = {}
        for row in reader:
            name = (row[column] or "").strip()
            if name:
                seen.setdefault(name)
    return list(seen)


def _collect_with_retry(
    collect: CollectFn, drug: str, retries: int, retry_wait: float
) -> CollectResult:
    for attempt in Retrying(
        stop=stop_after_attempt(retries), wait=wait_fixed(retry_wait), reraise=True
    ):
        with attempt:
            return collect(drug)
    return []  # unreachable, keeps type checkers happy


def run(
    sources: list[str],
    drugs: list[str],
    db_path: str | Path,
    data_dir: str | Path = "data",
    retries: int = 3,
    retry_wait: float = 1.0,
    show_progress: bool = False,
) -> Summary:
    summary = Summary()
    with connect(db_path) as conn:
        for source in sources:
            collect = REGISTRY[source]
            for drug in tqdm(drugs, desc=source, disable=not show_progress):
                try:
                    items = _collect_with_retry(collect, drug, retries, retry_wait)
                except Exception:  # noqa: BLE001 - one bad drug must not stop the run
                    logger.exception("collect failed: source=%s drug=%s", source, drug)
                    summary.collect_errors += 1
                    continue
                for raw, record in items:
                    try:
                        result = ingest_document(conn, raw, record, data_dir)
                    except Exception:  # noqa: BLE001
                        logger.exception("ingest raised: source=%s drug=%s", source, drug)
                        summary.failed += 1
                        continue
                    if result.status == "new":
                        summary.new += 1
                    elif result.status == "duplicate":
                        summary.duplicate += 1
                    else:
                        summary.failed += 1
                conn.commit()
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pharmeazor.collect_all")
    parser.add_argument("--sources", nargs="+", default=["fake"], choices=sorted(REGISTRY))
    parser.add_argument("--drugs-file", default="configs/drug_list.csv")
    parser.add_argument("--drug-column", default="DCI (nom de la substance)")
    parser.add_argument("--db", default="data/db/pharmeazor.sqlite")
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--limit", type=int, default=None, help="only the first N drugs")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    drugs = read_drugs(args.drugs_file, args.drug_column)
    if args.limit is not None:
        drugs = drugs[: args.limit]

    summary = run(args.sources, drugs, args.db, args.data_dir, show_progress=True)
    print(
        f"sources={args.sources} drugs={len(drugs)} new={summary.new} "
        f"duplicate={summary.duplicate} failed={summary.failed} "
        f"collect_errors={summary.collect_errors}"
    )
    return 0 if summary.ok else 1


if __name__ == "__main__":
    sys.exit(main())
