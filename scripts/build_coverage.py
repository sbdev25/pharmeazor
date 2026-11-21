"""Build the coverage table: pilot drugs x sources.

Nothing is typed by hand in the output. Facts come from:
  - configs/coverage_sources.csv (the list of sources and their authority level);
  - the manifests data/manual/manifest_*.csv (what was collected by hand);
  - the database (read-only), to confirm what is really ingested;
  - configs/coverage_manual.csv (only "none found by hand" facts, with who and when).
Outputs: docs/coverage.csv (one row per pilot drug per source) and docs/coverage.md.

"found" is not "ingested". If no database is found the script does not stop: it prints
"db not found, ingest status = pending" and collected documents that are not on HOLD are
shown as pending. For the nomenclature, a literal match means the DCI is written exactly
like the drug in the sheet; it never means "currently marketed" (the Retraits and Non
Renouvelés sheets are not parsed).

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
DB_DIR = ROOT / "data" / "db"
SOURCES_CSV = ROOT / "configs" / "coverage_sources.csv"
MANUAL = ROOT / "configs" / "coverage_manual.csv"
NOMENCLATURE = ROOT / "configs" / "nomenclature.csv"
OUT_CSV = ROOT / "docs" / "coverage.csv"
OUT_MD = ROOT / "docs" / "coverage.md"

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
NONE_FOUND = "none found by hand"
KINDS = {"manifest", "nomenclature", "table"}
DB_PATTERNS = ("*.sqlite", "*.sqlite3", "*.db")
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


def read_sources(path):
    sources = []
    for r in read_rows(path):
        if r["kind"] not in KINDS:
            raise SystemExit(f"Unknown kind in {path}: {r['kind']!r} (allowed: {sorted(KINDS)})")
        sources.append({**r, "authority_level": int(r["authority_level"])})
    return sources


def read_manifests(folder):
    groups = defaultdict(list)
    for path in sorted(Path(folder).glob("manifest_*.csv")):
        for row in read_rows(path):
            groups[(fold(row["drug"]), row["source"].strip().lower())].append(row)
    return groups


def read_manual(path):
    manual = {}
    for r in read_rows(path):
        if r["found"] != NONE_FOUND:
            raise SystemExit(f"Only {NONE_FOUND!r} facts are allowed in {path}: {r['found']!r}")
        if not r["checked_by"].strip() or not r["checked_on"].strip():
            raise SystemExit(f"checked_by and checked_on are required: {r}")
        manual[(fold(r["drug"]), r["source"].strip().lower())] = r
    return manual


def check_source_keys(groups, manual, sources):
    known = {s["key"] for s in sources}
    used = {key for _, key in groups} | {key for _, key in manual}
    unknown = sorted(used - known)
    if unknown:
        raise SystemExit(f"Source(s) {unknown} are not in configs/coverage_sources.csv")


def find_db(explicit=None):
    if explicit:
        return Path(explicit)
    found = sorted(p for pattern in DB_PATTERNS for p in DB_DIR.glob(pattern))
    return found[0] if found else None


def read_db_urls(path):
    """Return the set of source_url of the documents in the database, or None.

    The database is opened read-only, so this can never create or change it.
    """
    if path is None or not Path(path).exists():
        print("db not found, ingest status = pending")
        return None
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    try:
        conn = sqlite3.connect(uri, uri=True)
        try:
            return {r[0] for r in conn.execute("SELECT source_url FROM documents")}
        finally:
            conn.close()
    except sqlite3.Error:
        print("db not found, ingest status = pending")
        return None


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


def row_for(drug, src, groups, manual, nom, db_urls):
    key = src["key"]
    base = {"drug": drug, "source": key, "authority_level": src["authority_level"]}
    if src["kind"] == "nomenclature":
        exact, contains, brands = nomenclature_counts(nom, drug)
        found = (
            "literal match" if exact else "longer forms only (to verify)" if contains else "none"
        )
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
    if src["kind"] == "table":
        return {
            **base,
            "found": "table (not per drug)",
            "n_found": 0,
            "ingested": "no",
            "n_ingested": 0,
            "basis": "not in the database",
            "note": f"the {src['label']} table is not ingested",
        }
    rows = groups.get((fold(drug), key), [])
    fact = manual.get((fold(drug), key))
    if rows and fact:
        raise SystemExit(f"Conflict: {drug}/{key} is in a manifest and 'none found by hand'")
    if not rows:
        return {
            **base,
            "found": NONE_FOUND if fact else "not checked",
            "n_found": 0,
            "ingested": "no",
            "n_ingested": 0,
            "basis": "nothing collected",
            "note": fact["note"] if fact else "no manifest row and no manual fact",
        }
    n_hold = sum(on_hold(r) for r in rows)
    if db_urls is None:
        n_in, basis = 0, "manifest only (db not found)"
    else:
        n_in, basis = len({r["source_url"] for r in rows} & db_urls), "database"
    if n_in == len(rows):
        ingested = "yes"
    elif n_in or n_hold < len(rows):
        ingested = "pending"
    else:
        ingested = "no"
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


def build_rows(groups, manual, nom, db_urls, sources):
    return [row_for(d, s, groups, manual, nom, db_urls) for d in PILOT for s in sources]


def write_csv(rows, path):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def write_md(rows, groups, nom, db_urls, sources, path):
    all_rows = [r for g in groups.values() for r in g]
    per_source = defaultdict(int)
    for r in all_rows:
        per_source[r["source"]] += 1
    n_hold = sum(on_hold(r) for r in all_rows)
    db_text = "not found (ingest status = pending)"
    if db_urls is not None:
        db_text = f"{len(db_urls)} documents"
    sheet = nom[0].get("source_sheet", "") if nom else ""
    sha = (nom[0].get("source_sha256", "") if nom else "")[:12]
    per = ", ".join(f"{k} {v}" for k, v in sorted(per_source.items()))
    lines = [
        "# Coverage: pilot drugs x sources",
        "",
        f"Generated {date.today().isoformat()} by scripts/build_coverage.py.",
        f"Nomenclature: {sheet}, sha256 {sha}, {len(nom)} rows.",
        f"Manifests: {len(all_rows)} rows ({per}); on HOLD: {n_hold}; "
        f"not on HOLD: {len(all_rows) - n_hold}. Database: {db_text}.",
        "",
        "| Drug | " + " | ".join(s["label"] for s in sources) + " |",
        "|---|" + "---|" * len(sources),
    ]
    for drug in PILOT:
        cells = []
        for s in sources:
            r = next(x for x in rows if x["drug"] == drug and x["source"] == s["key"])
            count = f" ({r['n_found']})" if r["n_found"] else ""
            cells.append(f"{r['found']}{count}; ingested: {r['ingested']}")
        lines.append(f"| {drug} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "Legend:",
        '- found: collected by hand (a manifest row) or a manual fact with who and when; "none '
        'found by hand" is not evidence of absence.',
        "- ingested: yes = confirmed in the database; pending = collected, not on HOLD, not "
        "confirmed in the database; no = on HOLD, not collected, or not in the database.",
        '- Nomenclature "literal match" means the DCI is written exactly like the drug in the '
        'sheet; it does not mean "currently marketed" (the Retraits and Non Renouvelés sheets '
        "are not parsed). The nomenclature and the ANSM table are not ingested.",
        "- Details per drug and source: docs/coverage.csv.",
        "",
    ]
    Path(path).write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description="Build the coverage table")
    parser.add_argument("--db", default=None, help="SQLite database (default: data/db/*.sqlite)")
    args = parser.parse_args()
    sources = read_sources(SOURCES_CSV)
    groups = read_manifests(MANIFEST_DIR)
    if not groups:
        raise SystemExit("No manifest in data/manual: bring origin/develop into this branch.")
    manual = read_manual(MANUAL)
    check_source_keys(groups, manual, sources)
    nom = read_rows(NOMENCLATURE)
    db_urls = read_db_urls(find_db(args.db))
    rows = build_rows(groups, manual, nom, db_urls, sources)
    write_csv(rows, OUT_CSV)
    write_md(rows, groups, nom, db_urls, sources, OUT_MD)
    print(f"Wrote {len(rows)} rows to {OUT_CSV} and {OUT_MD}")
    all_rows = [r for g in groups.values() for r in g]
    hold = sum(on_hold(r) for r in all_rows)
    print(f"Manifest rows: {len(all_rows)}; on HOLD: {hold}; not on HOLD: {len(all_rows) - hold}")


if __name__ == "__main__":
    main()
