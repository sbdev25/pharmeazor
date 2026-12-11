"""Ingest hand-collected documents listed in a manifest CSV.

Usage:
    python -m pharmeazor.ingest_manual docs/manifest_template.csv
    python -m pharmeazor.ingest_manual data/manual/manifest.csv --db data/db/pharmeazor.sqlite

Only reads files already saved by hand (robots_status is always "manual").
No network access. A bad row never stops the run. Exit code: 0 all good
(duplicates are fine), 1 if any row failed, 2 if the manifest is unusable.
"""

from __future__ import annotations

import argparse
import csv
import logging
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from pharmeazor.store.db import connect
from pharmeazor.store.ingest import ingest_document
from pharmeazor.store.models import DocumentRecord

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = (
    "file_path",
    "drug",
    "source",
    "source_url",
    "collected_at",
    "language",
    "authority_level",
    "format",
    "source_version",
    "doc_type",
    "notes",
)
DOC_TYPES = ("RCP", "leaflet", "combined", "table")


class ManifestError(ValueError):
    """The manifest file itself is unusable (missing columns, unreadable)."""


@dataclass
class Summary:
    new: int = 0
    duplicate: int = 0
    failed: int = 0

    @property
    def ok(self) -> bool:
        return self.failed == 0


def read_manifest(path: str | Path) -> list[dict[str, str]]:
    """Read the manifest rows as stripped strings. Blank lines are skipped."""
    with open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        fields = reader.fieldnames or []
        missing = [c for c in REQUIRED_COLUMNS if c not in fields]
        if missing:
            raise ManifestError(f"missing columns: {', '.join(missing)}")
        rows = []
        for raw in reader:
            row = {k: (v or "").strip() for k, v in raw.items() if k is not None}
            if any(row.values()):
                rows.append(row)
    return rows


def build_record(row: dict[str, str]) -> DocumentRecord:
    """Build the provenance record of one manifest row. Raises ValueError if invalid."""
    doc_type = row["doc_type"]
    if doc_type not in DOC_TYPES:
        raise ValueError(f"doc_type must be one of {DOC_TYPES}, got {doc_type!r}")
    license_notes = f"doc_type={doc_type}"
    if row["notes"]:
        license_notes += f"; {row['notes']}"
    return DocumentRecord(
        drug_name=row["drug"],
        source_name=row["source"],
        source_url=row["source_url"],
        collected_at=datetime.fromisoformat(row["collected_at"]),
        language=row["language"],
        authority_level=int(row["authority_level"]),
        format=row["format"],
        robots_status="manual",
        license_notes=license_notes,
        source_version=row["source_version"] or None,
    )


def ingest_rows(conn, rows: list[dict[str, str]], data_dir: Path, base_dir: Path) -> Summary:
    summary = Summary()
    for line_no, row in enumerate(rows, start=2):  # line 1 is the header
        label = f"line {line_no} ({row.get('file_path', '?')})"
        try:
            record = build_record(row)
            path = Path(row["file_path"])
            if not path.is_absolute():
                path = base_dir / path
            if not path.is_file():
                raise FileNotFoundError(f"file not found: {path}")
            result = ingest_document(conn, path.read_bytes(), record, data_dir=data_dir)
        except (ValueError, OSError) as exc:  # pydantic ValidationError is a ValueError
            summary.failed += 1
            print(f"FAILED    {label}: {exc}")
            continue
        if result.status == "new":
            summary.new += 1
        elif result.status == "duplicate":
            summary.duplicate += 1
        else:
            summary.failed += 1
        extra = f" {result.reason}" if result.reason else ""
        print(f"{result.status.upper():9} {label} {result.doc_id or ''}{extra}")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ingest manually collected documents.")
    parser.add_argument("manifest", help="manifest CSV (see docs/manifest_template.csv)")
    parser.add_argument("--db", default="data/db/pharmeazor.sqlite")
    parser.add_argument("--data-dir", default="data")
    parser.add_argument(
        "--base-dir", default=".", help="folder that file_path values are relative to"
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    try:
        rows = read_manifest(args.manifest)
    except (ManifestError, OSError) as exc:
        print(f"manifest error: {exc}", file=sys.stderr)
        return 2

    with connect(args.db) as conn:
        summary = ingest_rows(conn, rows, Path(args.data_dir), Path(args.base_dir))

    print(f"new={summary.new} duplicate={summary.duplicate} failed={summary.failed}")
    return 0 if summary.ok else 1


if __name__ == "__main__":
    sys.exit(main())
