"""Build the name-dictionary seed (brand <-> DCI <-> ATC).

Inputs : configs/nomenclature.csv (ministry list, M2) and
         configs/drug_list.csv (teacher's 40 drugs, indicative ATC).
Output : configs/drug_dictionary.csv

Rules:
- ATC comes ONLY from the teacher's list and is marked unconfirmed.
- ATC is filled only on an exact normalized DCI match.
- Combination products and unmatched rows are flagged, never guessed.
- Original wording is kept; normalized text goes in separate columns.
"""

from __future__ import annotations

import argparse
import csv
import logging
import re
import unicodedata
from collections import Counter
from pathlib import Path

logger = logging.getLogger(__name__)

ATC_STATUS = "indicative_unconfirmed"
ATC_SOURCE = "teacher list 2026-11-10 (configs/drug_list.csv)"

OUT_COLUMNS = [
    "entry_id",
    "source_sheet_row",
    "brand_original",
    "brand_normalized",
    "dci_original",
    "dci_normalized",
    "form",
    "dosage",
    "match_type",
    "drug_list_n",
    "drug_list_dci",
    "drug_class",
    "atc_code",
    "atc_status",
    "atc_source",
    "source_file",
    "source_sha256",
]


def normalize_text(value: str | None) -> str:
    """Lowercase, strip accents, collapse spaces, tidy ' + '. Digits untouched."""
    text = unicodedata.normalize("NFKD", value or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.casefold()
    text = re.sub(r"\s*\+\s*", " + ", text)
    return re.sub(r"\s+", " ", text).strip()


def _read_rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    """Read a CSV (utf-8, with or without BOM; ',' or ';' delimiter)."""
    with path.open(encoding="utf-8-sig", newline="") as fh:
        first_line = fh.readline()
        delimiter = ";" if first_line.count(";") > first_line.count(",") else ","
        fh.seek(0)
        reader = csv.DictReader(fh, delimiter=delimiter)
        fields = list(reader.fieldnames or [])
        return fields, list(reader)


def _find_column(fields: list[str], *needles: str) -> str:
    """Return the first header containing one of the needles (case-insensitive)."""
    for field in fields:
        low = field.strip().casefold()
        if any(low.startswith(n) or n in low for n in needles):
            return field
    raise KeyError(f"No column matching {needles} in {fields}")


def load_drug_list(path: Path) -> dict[str, list[dict[str, str]]]:
    """Index the teacher's list by normalized DCI (a list, to detect duplicates)."""
    fields, rows = _read_rows(path)
    col_n = fields[0]  # "N°" - first column; its exact character may vary
    col_class = _find_column(fields, "classe")
    col_dci = _find_column(fields, "dci")
    col_atc = _find_column(fields, "atc")
    index: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        dci = (row.get(col_dci) or "").strip()
        if not dci:
            continue
        item = {
            "n": (row.get(col_n) or "").strip(),
            "dci": dci,
            "class": (row.get(col_class) or "").strip(),
            "atc": (row.get(col_atc) or "").strip(),
        }
        index.setdefault(normalize_text(dci), []).append(item)
    return index


def _match(dci_norm: str, index: dict[str, list[dict[str, str]]]):
    """Return (match_type, drug_list_item or None)."""
    if dci_norm in index and len(index[dci_norm]) == 1:
        return "exact", index[dci_norm][0]
    if dci_norm in index:  # same DCI twice in the teacher's list: do not guess
        return "none", None
    if " + " in dci_norm:
        parts = [p.strip() for p in dci_norm.split(" + ")]
        if any(p in index for p in parts):
            return "combination_contains", None
    return "none", None


def build_dictionary(nomenclature_path: Path, drug_list_path: Path) -> list[dict[str, str]]:
    """Build the dictionary rows (one per nomenclature row)."""
    index = load_drug_list(drug_list_path)
    _, nomen_rows = _read_rows(nomenclature_path)
    out: list[dict[str, str]] = []
    for i, row in enumerate(nomen_rows, start=1):
        dci_orig = row.get("dci", "") or ""
        brand_orig = row.get("brand", "") or ""
        dci_norm = normalize_text(dci_orig)
        match_type, item = _match(dci_norm, index)
        entry = {
            "entry_id": f"dict_{i:04d}",
            "source_sheet_row": row.get("source_sheet_row", ""),
            "brand_original": brand_orig,
            "brand_normalized": normalize_text(brand_orig),
            "dci_original": dci_orig,
            "dci_normalized": dci_norm,
            "form": row.get("form", "") or "",
            "dosage": row.get("dosage", "") or "",
            "match_type": match_type,
            "drug_list_n": item["n"] if item else "",
            "drug_list_dci": item["dci"] if item else "",
            "drug_class": item["class"] if item else "",
            "atc_code": item["atc"] if item else "",
            "atc_status": ATC_STATUS if item and item["atc"] else "",
            "atc_source": ATC_SOURCE if item and item["atc"] else "",
            "source_file": row.get("source_file", "") or "",
            "source_sha256": row.get("source_sha256", "") or "",
        }
        out.append(entry)
    return out


def write_dictionary(rows: list[dict[str, str]], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=OUT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows: list[dict[str, str]], drug_list_path: Path) -> str:
    """Counts + the teacher's drugs that found no exact nomenclature row."""
    counts = Counter(r["match_type"] for r in rows)
    index = load_drug_list(drug_list_path)
    matched_n = {r["drug_list_n"] for r in rows if r["match_type"] == "exact"}
    lines = [
        f"rows: {len(rows)}",
        f"distinct brands (normalized): {len({r['brand_normalized'] for r in rows})}",
        f"distinct DCI (normalized): {len({r['dci_normalized'] for r in rows})}",
        f"match_type: {dict(counts)}",
        "teacher's drugs with NO exact nomenclature row (to review by hand):",
    ]
    missing = [it for items in index.values() for it in items if it["n"] not in matched_n]
    lines += [f"  - N={it['n']} {it['dci']}" for it in missing] or ["  (none)"]
    return "\n".join(lines)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nomenclature", default="configs/nomenclature.csv", type=Path)
    parser.add_argument("--drug-list", default="configs/drug_list.csv", type=Path)
    parser.add_argument("--out", default="configs/drug_dictionary.csv", type=Path)
    args = parser.parse_args()
    rows = build_dictionary(args.nomenclature, args.drug_list)
    write_dictionary(rows, args.out)
    logger.info("written: %s", args.out)
    logger.info("%s", summarize(rows, args.drug_list))


if __name__ == "__main__":
    main()
