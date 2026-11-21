"""Build the coverage table: pilot drugs x sources.

Nothing is typed by hand in the output. Facts come from:
  - the manifests data/manual/manifest_*.csv (what was collected by hand);
  - the database, optional with --db (what is really ingested);
  - configs/coverage_manual.csv ("none found by hand" facts, with who and when).
Outputs: docs/coverage.csv (one row per pilot drug per source) and docs/coverage.md.
"found" is not "ingested". For the nomenclature, a literal match means the DCI is
written exactly like the drug in the sheet; it never means "currently marketed"
(the Retraits and Non Renouvelés sheets are not parsed).
Usage: python scripts/build_coverage.py [--db data/db/<file>.sqlite]
"""

import argparse
import csv
import re
import sqlite3
import unicodedata
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_DIR = ROOT / "data" / "manual"
MANUAL = ROOT / "configs" / "coverage_manual.csv"
NOMENCLATURE = ROOT / "configs" / "nomenclature.csv"
OUT_CSV = ROOT / "docs" / "coverage.csv"
OUT_MD = ROOT / "docs" / "coverage.md"

# The 10 pilot drugs, spelled as in configs/drug_list.csv (M1 to confirm the list).
PILOT = [
    "paracétamol",
    "ibuprofène",
    "acide acétylsalicylique",
    "clarithromycine",
    "métronidazole",
    "amoxicilline",
    "ramipril",
    "valsartan",
    "bisoprolol",
    "amlodipine",
]
# key, label, authority level
SOURCES = [
    ("anpp", "ANPP", 1),
    ("nomenclature", "Nomenclature", 2),
    ("ansm", "ANSM Thésaurus", 3),
    ("dailymed_ema", "DailyMed/EMA", 3),
    ("pharmnet", "Pharm'Net", 4),
    ("medalgerie", "MEDAlgérie", 4),
    ("dzairpharma", "dzair-pharma", 4),
]
ALLOWED_MANUAL = {"none found by hand", "combinations only", "not checked"}
DEFAULT_FOUND = {
    "ansm": "table not delivered",
    "dailymed_ema": "not checked",
    "medalgerie": "not checked",
    "dzairpharma": "not checked",
}
DEFAULT_NOTE = {
    "ansm": "interactions_ansm.csv not delivered yet (M4); the table is not ingested",
    "dailymed_ema": "not checked",
    "medalgerie": "not checked: no registration until the teacher answers",
    "dzairpharma": "not checked: manual, minimal use only",
}
COLUMNS = [
    "drug",
    "source",
    "authority_level",
    "found",
    "n_found",
    "ingested",
    "n_ingested",
    "basis",
    "note",
]


def fold(text):
    """Lower case, no accents, single spaces: for comparing names only."""
    text = unicodedata.normalize("NFKD", str(text or ""))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(text.split()).casefold()


def read_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read_manifests(folder):
    groups = defaultdict(list)
    for path in sorted(Path(folder).glob("manifest_*.csv")):
        for row in read_rows(path):
            groups[(fold(row["drug"]), row["source"].strip().lower())].append(row)
    return groups


def read_manual(path):
    manual = {}
    for r in read_rows(path):
        if r["found"] not in ALLOWED_MANUAL:
            raise SystemExit(f"Unknown 'found' value in {path}: {r['found']!r}")
        if not r["checked_by"].strip() or not r["checked_on"].strip():
            raise SystemExit(f"checked_by and checked_on are required: {r}")
        manual[(fold(r["drug"]), r["source"].strip().lower())] = r
    return manual


def read_db_urls(path):
    """Return the set of source_url of the documents in the database, or None."""
    if path is None:
        return None
    if not Path(path).exists():
        raise SystemExit(f"Database not found: {path}")
    conn = sqlite3.connect(path)
    try:
        return {r[0] for r in conn.execute("SELECT source_url FROM documents")}
    finally:
        conn.close()


def on_hold(row):
    return re.search(r"\bHOLD\b", row.get("notes") or "") is not None


def nomenclature_counts(nom, drug):
    """Exact DCI rows, rows whose DCI contains the name (salts, combinations), brands."""
    target = fold(drug)
    pattern = re.compile(rf"\b{re.escape(target)}\b")
    exact, contains, brands = 0, 0, set()
    for r in nom:
        d = fold(r.get("dci"))
        if d == target:
            exact += 1
            brands.add(fold(r.get("brand")))
        elif pattern.search(d):
            contains += 1
    return exact, contains, len(brands)


def row_for(drug, key, level, groups, manual, nom, db_urls):
    base = {"drug": drug, "source": key, "authority_level": level}
    if key == "nomenclature":
        exact, contains, brands = nomenclature_counts(nom, drug)
        if exact:
            found = "literal match"
        elif contains:
            found = "longer forms only (to verify)"
        else:
            found = "none"
        note = f"{exact} exact DCI rows, {brands} brands; {contains} rows with a longer DCI string"
        return {
            **base,
            "found": found,
            "n_found": exact,
            "ingested": "no",
            "n_ingested": 0,
            "basis": "the nomenclature is not ingested in the database",
            "note": note,
        }
    rows = groups.get((fold(drug), key), [])
    fact = manual.get((fold(drug), key))
    if rows and fact and fact["found"] == "none found by hand":
        raise SystemExit(f"Conflict: {drug}/{key} is in a manifest but 'none found by hand'")
    if rows:
        n_hold = sum(on_hold(r) for r in rows)
        if db_urls is None:
            n_in = 0
            ingested = "no" if n_hold == len(rows) else "pending"
            basis = "manifest only (database not checked)"
        else:
            n_in = len({r["source_url"] for r in rows} & db_urls)
            if n_in == len(rows):
                ingested = "yes"
            elif n_in or n_hold < len(rows):
                ingested = "pending"
            else:
                ingested = "no"
            basis = "database"
        formats = ", ".join(sorted({r.get("format", "") for r in rows}))
        return {
            **base,
            "found": "found",
            "n_found": len(rows),
            "ingested": ingested,
            "n_ingested": n_in,
            "basis": basis,
            "note": f"{len(rows)} in manifest; {n_hold} on HOLD; formats: {formats}",
        }
    found = fact["found"] if fact else DEFAULT_FOUND.get(key, "not checked")
    note = fact["note"] if fact else DEFAULT_NOTE.get(key, "")
    return {
        **base,
        "found": found,
        "n_found": 0,
        "ingested": "no",
        "n_ingested": 0,
        "basis": "nothing collected",
        "note": note,
    }


def build_rows(groups, manual, nom, db_urls):
    return [
        row_for(drug, key, level, groups, manual, nom, db_urls)
        for drug in PILOT
        for key, _label, level in SOURCES
    ]


def write_csv(rows, path):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def write_md(rows, groups, nom, db_urls, path):
    labels = {k: lab for k, lab, _ in SOURCES}
    all_rows = [r for g in groups.values() for r in g]
    per_source = defaultdict(int)
    for r in all_rows:
        per_source[r["source"]] += 1
    n_hold = sum(on_hold(r) for r in all_rows)
    db_text = "not checked" if db_urls is None else f"{len(db_urls)} documents"
    sheet = nom[0].get("source_sheet", "") if nom else ""
    sha = (nom[0].get("source_sha256", "") if nom else "")[:12]
    lines = [
        "# Coverage: pilot drugs x sources",
        "",
        f"Generated {date.today().isoformat()} by scripts/build_coverage.py from the manifests, "
        "the optional database and configs/coverage_manual.csv.",
        f"Nomenclature: {sheet}, sha256 {sha}, {len(nom)} rows.",
        f"Manifests: {len(all_rows)} rows ("
        + ", ".join(f"{k} {v}" for k, v in sorted(per_source.items()))
        + f"); on HOLD: {n_hold}; not on HOLD: {len(all_rows) - n_hold}. Database: {db_text}.",
        "",
        "| Drug | " + " | ".join(labels[k] for k, _, _ in SOURCES) + " |",
        "|---|" + "---|" * len(SOURCES),
    ]
    for drug in PILOT:
        cells = []
        for key, _label, _level in SOURCES:
            r = next(x for x in rows if x["drug"] == drug and x["source"] == key)
            count = f" ({r['n_found']})" if r["n_found"] else ""
            cells.append(f"{r['found']}{count}; ingested: {r['ingested']}")
        lines.append(f"| {drug} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "Legend:",
        "- found: collected by hand (a manifest row), or a manual fact with who and when. "
        '"none found by hand" is not evidence of absence.',
        "- ingested: yes = confirmed in the database; no = not in the database or on HOLD "
        "or nothing collected; pending = in a manifest without HOLD, not confirmed.",
        '- Nomenclature "literal match" means the DCI is written exactly like the drug in the '
        'sheet; it does not mean "currently marketed" (the Retraits and Non Renouvelés sheets '
        "are not parsed). The nomenclature and the ANSM table are not ingested.",
        "- Details per drug and source: docs/coverage.csv.",
        "",
    ]
    Path(path).write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description="Build the coverage table")
    parser.add_argument("--db", default=None, help="SQLite database to check ingested documents")
    args = parser.parse_args()
    groups = read_manifests(MANIFEST_DIR)
    if not groups:
        raise SystemExit("No manifest in data/manual: merge origin/develop first.")
    manual = read_manual(MANUAL)
    nom = read_rows(NOMENCLATURE)
    db_urls = read_db_urls(args.db)
    rows = build_rows(groups, manual, nom, db_urls)
    write_csv(rows, OUT_CSV)
    write_md(rows, groups, nom, db_urls, OUT_MD)
    print(f"Wrote {len(rows)} rows to {OUT_CSV} and {OUT_MD}")
    all_rows = [r for g in groups.values() for r in g]
    hold = sum(on_hold(r) for r in all_rows)
    print(f"Manifest rows: {len(all_rows)}; on HOLD: {hold}; not on HOLD: {len(all_rows) - hold}")


if __name__ == "__main__":
    main()
