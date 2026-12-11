# scripts/mark_note_only.py
"""Prefix the reason of selected disagreement rows with a note-only mark."""

import csv
import logging
from pathlib import Path

PREFIX = "Note seule, non compté. "
IDS = {"D002", "D004", "D005", "D006"}


def mark_note_only(path: Path, ids: set[str] = IDS) -> int:
    raw = path.read_bytes()
    encoding = "utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"
    newline = "\r\n" if raw.split(b"\n", 1)[0].endswith(b"\r") else "\n"
    with path.open(encoding=encoding, newline="") as handle:
        reader = csv.DictReader(handle)
        fields, rows = list(reader.fieldnames or []), list(reader)
    changed = 0
    for row in rows:
        if row["disagreement_id"] in ids and not row["reason"].startswith(PREFIX):
            row["reason"] = PREFIX + row["reason"]
            changed += 1
    with path.open("w", encoding=encoding, newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator=newline)
        writer.writeheader()
        writer.writerows(rows)
    return changed


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    logging.info("rows changed: %d", mark_note_only(Path("eval/disagreements.csv")))
