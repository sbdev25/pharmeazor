"""Coverage table: pilot drugs x sources.

Facts come from the database (read-only), configs/coverage_facts.csv (hand facts
with evidence) and, for ANSM, the CSV (path given, kept outside Git).
Nothing is typed into the output. "Found" is not "ingested".
"""

from __future__ import annotations

import argparse
import csv
import re
import sqlite3
import unicodedata
from datetime import date
from pathlib import Path

SOURCES = ["anpp", "ministry", "pharmnet", "ansm", "dailymed", "ema"]
NO_RECORD = "not searched (no record)"
MANIFEST = {
    "anpp": "data/manual/manifest_anpp.csv",
    "ministry": "data/manual/manifest_nomenclature.csv",
    "pharmnet": "data/manual/manifest_pharmnet.csv",
    "ansm": "data/manual/manifest_ansm.csv",
    "dailymed": "data/manual/manifest_dailymed_verified.csv",
}
NO_ANSM_NAME = "no entry under this name (not 'no interaction'; not counted as a source)"


def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(text.split()).casefold()


def read_csv(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def ansm_pairs(rows: list[dict[str, str]], drug: str) -> int:
    """Distinct unordered pairs whose drug_a or drug_b contains the drug as a whole word."""
    pattern = re.compile(rf"\b{re.escape(fold(drug))}\b")
    pairs = {
        frozenset((fold(r["drug_a"]), fold(r["drug_b"])))
        for r in rows
        if pattern.search(fold(r["drug_a"])) or pattern.search(fold(r["drug_b"]))
    }
    return len(pairs)


def db_status(source: str, notes: list[str]) -> str:
    n = len(notes)
    if source == "ministry":
        salt = all("salt tier" in x for x in notes)
        return f"ingested ({n}; salt form)" if salt else f"ingested ({n}; plain DCI)"
    return f"ingested ({n})"


def read_db(path: Path) -> dict[tuple[str, str], list[str]]:
    uri = path.resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    try:
        out: dict[tuple[str, str], list[str]] = {}
        q = "select drug_name, source_name, license_notes from documents"
        for drug, source, notes in conn.execute(q):
            out.setdefault((fold(drug), source), []).append(notes or "")
        return out
    finally:
        conn.close()


def build(pilot, db, facts, ansm_rows, ansm_in_db):
    rows = []
    for drug in pilot:
        for source in SOURCES:
            docs = db.get((fold(drug), source), [])
            fact = facts.get((fold(drug), source))
            evidence_parts = []
            if docs and source in MANIFEST:
                evidence_parts.append(MANIFEST[source])
            if fact and fact["evidence"]:
                evidence_parts.append(fact["evidence"])
            evidence = "; ".join(evidence_parts)
            checked_on = fact.get("checked_on", "") if fact else ""
            if source == "ansm":
                if not ansm_in_db:
                    status = NO_RECORD
                elif ansm_rows is None:
                    status = "ingested (table; pair count not computed, CSV not given)"
                else:
                    n = ansm_pairs(ansm_rows, drug)
                    status = (
                        f"ingested; interactions only; {n} distinct "
                        f"pair{'s' if n != 1 else ''} under this name"
                        if n
                        else NO_ANSM_NAME
                    )
            elif docs:
                status = db_status(source, docs)
            elif fact:
                status = fact["status"]
            else:
                status = NO_RECORD
            rows.append(
                {
                    "drug": drug,
                    "source": source,
                    "status": status,
                    "n_docs": len(docs) if source != "ansm" else "shared doc",
                    "evidence": evidence,
                    "checked_on": checked_on,
                }
            )
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/db/pharmeazor.sqlite")
    ap.add_argument("--pilot", default="configs/pilot_set.csv")
    ap.add_argument("--facts", default="configs/coverage_facts.csv")
    ap.add_argument("--ansm", default=None, help="path to interactions_ansm.csv (outside Git)")
    ap.add_argument("--out", default="docs/coverage_table")
    args = ap.parse_args()

    pilot = [r["dci_drug_list"] for r in read_csv(Path(args.pilot)) if r["role"] == "pilot"]
    facts = {(fold(r["drug"]), r["source"]): r for r in read_csv(Path(args.facts))}
    db = read_db(Path(args.db))
    ansm_rows = read_csv(Path(args.ansm)) if args.ansm else None
    ansm_in_db = any(k[1] == "ansm" for k in db)
    rows = build(pilot, db, facts, ansm_rows, ansm_in_db)

    out = Path(args.out)
    with open(out.with_suffix(".csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    lines = [
        "# Coverage table: pilot drugs x sources",
        "",
        f"Generated {date.today().isoformat()} by scripts/build_coverage_table.py "
        f"from the database ({sum(len(v) for v in db.values())} documents), "
        "configs/coverage_facts.csv and the ANSM CSV.",
        "",
        "| Drug | " + " | ".join(SOURCES) + " |",
        "|---|" + "---|" * len(SOURCES),
    ]
    for drug in pilot:
        cells = [
            next(r["status"] for r in rows if r["drug"] == drug and r["source"] == s)
            for s in SOURCES
        ]
        lines.append(f"| {drug} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "Legend: ingested = in the database; found; not ingested = collected by hand, not in",
        "the database; not searched = no search note, no manifest row. ANSM covers",
        "interactions only and",
        "the pair count is a name match, not class membership. Never filled from memory.",
        "",
    ]
    out.with_suffix(".md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"wrote {len(rows)} rows to {out}.csv and {out}.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
