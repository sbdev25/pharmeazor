"""Build docs/coverage.md (drugs x sources) from the collection DB + evidence file.

collected   -> only from the DB (or an evidence row, for the ministry sheet)
everything else -> docs/coverage_status.csv, evidence required.
No drug fact is produced here: names come from configs/drug_list.csv.
"""

from __future__ import annotations

import argparse
import csv
import logging
import re
import sqlite3
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent
DRUG_LIST = ROOT / "configs" / "drug_list.csv"
STATUS_FILE = ROOT / "docs" / "coverage_status.csv"
OUT_MD = ROOT / "docs" / "coverage.md"
DEFAULT_DB = ROOT / "data" / "db" / "pharmeazor.sqlite"  # verify in step 0

# Verify these three against the real DB (step 0).
DB_TABLE = "documents"
DB_DRUG_COL = "drug_name"
DB_SOURCE_COL = "source_name"

SOURCES = {
    "ministry": "Ministry nomenclature",
    "pharmnet": "Pharm'Net",
    "medalgerie": "MEDAlgérie",
    "dzair_pharma": "dzair-pharma",
    "anpp": "ANPP RCP/leaflets",
    "ansm": "ANSM Thésaurus",
    "dailymed_ema": "DailyMed / EMA",
}
# key = lowercase letters/digits only of DocumentRecord.source_name
SOURCE_ALIASES = {
    "ministry": "ministry",
    "nomenclature": "ministry",
    "pharmnet": "pharmnet",
    "medalgerie": "medalgerie",
    "dzairpharma": "dzair_pharma",
    "anpp": "anpp",
    "ansm": "ansm",
    "dailymed": "dailymed_ema",
    "ema": "dailymed_ema",
}
STATUSES = ("collected", "not_available", "not_checked", "pending", "dropped")
LEGEND = {
    "collected": "at least 1 document stored for this drug and source "
    "(ministry column: the name was found by literal match, not a leaflet)",
    "not_available": "someone checked this source for this drug and found "
    "nothing (evidence required)",
    "not_checked": "nobody has looked yet (default)",
    "pending": "blocked by a person or a decision (evidence says which)",
    "dropped": "source excluded by the audit",
}

log = logging.getLogger("coverage")


class Drug(NamedTuple):
    n: str
    cls: str
    dci: str


class Cell(NamedTuple):
    status: str
    count: int
    evidence: str


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(s.casefold().split())


def _key(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", _norm(s))


def load_drugs(path: Path) -> list[Drug]:
    text = path.read_text(encoding="utf-8-sig")
    first = text.splitlines()[0]
    delim = ";" if first.count(";") > first.count(",") else ","
    reader = csv.DictReader(text.splitlines(), delimiter=delim)
    cols = reader.fieldnames or []
    c_n = next(c for c in cols if c.startswith("N"))
    c_cls = next(c for c in cols if c.startswith("Classe"))
    c_dci = next(c for c in cols if c.startswith("DCI"))
    return [
        Drug(r[c_n].strip(), r[c_cls].strip(), r[c_dci].strip())
        for r in reader
        if (r[c_dci] or "").strip()
    ]


def load_overrides(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    rows: list[dict[str, str]] = []
    with path.open(encoding="utf-8", newline="") as f:
        for i, r in enumerate(csv.DictReader(f), start=2):
            r = {k: (v or "").strip() for k, v in r.items()}
            if r["source"] not in SOURCES:
                raise ValueError(f"line {i}: unknown source {r['source']!r}")
            if r["status"] not in STATUSES:
                raise ValueError(f"line {i}: unknown status {r['status']!r}")
            if not r["evidence"]:
                raise ValueError(f"line {i}: evidence is required")
            rows.append(r)
    return rows


def load_db_counts(db: Path | None, drugs: list[Drug]) -> tuple[Counter, Counter] | None:
    """Count stored documents per (drug_n, source). Unknown names are reported,
    never guessed (real name matching is Week 2)."""
    if db is None or not db.exists():
        return None
    by_name = {_norm(d.dci): d.n for d in drugs}
    counts: Counter = Counter()
    unmatched: Counter = Counter()
    con = sqlite3.connect(db)
    try:
        rows = con.execute(f"SELECT {DB_DRUG_COL}, {DB_SOURCE_COL} FROM {DB_TABLE}").fetchall()
    finally:
        con.close()
    for name, source in rows:
        src = SOURCE_ALIASES.get(_key(source or ""))
        n = by_name.get(_norm(name or ""))
        if src is None:
            unmatched[f"source:{source}"] += 1
        elif n is None:
            unmatched[f"drug:{name}"] += 1
        else:
            counts[(n, src)] += 1
    return counts, unmatched


def compute_grid(
    drugs: list[Drug],
    counts: Counter | None,
    overrides: list[dict[str, str]],
) -> dict[tuple[str, str], Cell]:
    wild = {r["source"]: r for r in overrides if r["drug_n"] == "*"}
    specific = {(r["drug_n"], r["source"]): r for r in overrides if r["drug_n"] != "*"}
    known = {d.n for d in drugs}
    for n, _ in specific:
        if n not in known:
            raise ValueError(f"override for unknown drug number {n!r}")
    counts = counts or Counter()
    grid: dict[tuple[str, str], Cell] = {}
    for d in drugs:
        for s in SOURCES:
            c = counts.get((d.n, s), 0)
            sp = specific.get((d.n, s))
            if c > 0:
                if sp and sp["status"] != "collected":
                    raise ValueError(
                        f"drug {d.n}/{s}: DB has {c} document(s) but the "
                        f"evidence file says {sp['status']}"
                    )
                grid[(d.n, s)] = Cell("collected", c, f"{c} document(s) in DB")
                continue
            ov = sp or wild.get(s)
            if ov:
                grid[(d.n, s)] = Cell(ov["status"], 0, ov["evidence"])
            else:
                grid[(d.n, s)] = Cell("not_checked", 0, "")
    return grid


def _cell_text(c: Cell) -> str:
    if c.status == "collected" and c.count:
        return f"collected ({c.count})"
    return c.status


def render(
    drugs: list[Drug],
    grid: dict[tuple[str, str], Cell],
    db_note: str,
    unmatched: Counter,
) -> str:
    out = [
        "# Coverage table: drugs x sources",
        "",
        f"Generated by `eval/build_coverage.py` on {date.today().isoformat()}. "
        "Do not edit by hand: edit `docs/coverage_status.csv`, then re-run.",
        f"Collection data: {db_note}",
        "",
        "## Legend",
        "",
    ]
    out += [f"- `{k}`: {v}" for k, v in LEGEND.items()]
    out += ["", "## Table", ""]
    head = ["N°", "Class", "DCI"] + [SOURCES[s] for s in SOURCES]
    out.append("| " + " | ".join(head) + " |")
    out.append("|" + "---|" * len(head))
    for d in drugs:
        cells = [_cell_text(grid[(d.n, s)]) for s in SOURCES]
        row = [d.n, d.cls, d.dci.replace("|", "/")] + cells
        out.append("| " + " | ".join(row) + " |")
    out += ["", "## Summary per source", ""]
    out.append("| Source | " + " | ".join(STATUSES) + " |")
    out.append("|" + "---|" * (len(STATUSES) + 1))
    for s, label in SOURCES.items():
        tally = Counter(grid[(d.n, s)].status for d in drugs)
        out.append(f"| {label} | " + " | ".join(str(tally[st]) for st in STATUSES) + " |")
    notes: Counter = Counter()
    for (_n, s), c in grid.items():
        if c.status in ("not_available", "pending", "dropped"):
            notes[(s, c.status, c.evidence)] += 1
    out += ["", "## Gaps and why", ""]
    if not notes:
        out.append("- No documented gap yet (everything else is `not_checked`).")
    for (s, st, ev), k in sorted(notes.items()):
        out.append(f"- **{SOURCES[s]}**: `{st}` for {k} drug(s): {ev}")
    out += ["", "## Records that matched no drug or source", ""]
    if not unmatched:
        out.append("- None.")
    for k, v in unmatched.most_common(20):
        out.append(f"- `{k}`: {v} record(s) (not counted, not guessed)")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    ap.add_argument("--out", type=Path, default=OUT_MD)
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    drugs = load_drugs(DRUG_LIST)
    overrides = load_overrides(STATUS_FILE)
    loaded = load_db_counts(args.db, drugs)
    if loaded is None:
        counts, unmatched = None, Counter()
        note = f"no database found (`{args.db.name}`): nothing counted as collected."
    else:
        counts, unmatched = loaded
        note = f"read from `{args.db.name}` ({sum(counts.values())} matched documents)."
    grid = compute_grid(drugs, counts, overrides)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render(drugs, grid, note, unmatched), encoding="utf-8")
    log.info("wrote %s (%d drugs x %d sources)", args.out, len(drugs), len(SOURCES))


if __name__ == "__main__":
    main()
