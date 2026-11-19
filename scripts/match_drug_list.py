"""Literal match of the official 40-drug list against the ministry nomenclature.

Rules (agreed with M5):
- Normalization only: uppercase, trim/collapse spaces, strip accents.
- No spelling correction, no fuzzy matching.
- "yes"        = the normalized DCI equals a sheet DCI and all matching rows
                 use one identical original spelling.
- "to verify"  = anything that is not a clean literal match (salts,
                 combinations, extra words, spelling variants). Never resolved
                 automatically; the remark gives the reason.
- "no"         = nothing found, even by containment. Synonyms are NOT excluded.
"yes" only means the name appears in the sheet. ATC is not checked here.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import logging
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger("match_drug_list")

NOMENCLATURE_SHA256 = "eb103b703e4aab1a4af8847399754d2f90acbd62ddfa389195686251135cde01"
SOURCE_XLSX_SHA256 = "950617aaf9fc1417be4fd9624a7f880c6aa753d91cbfa8d903a9646969c65dee"
SOURCE_XLSX_SIZE = 1252820
DOWNLOAD_DATE = "2026-11-18"
MAX_RELATED = 10

COLUMNS = [
    "drug_no",
    "class",
    "atc_indicative",
    "dci_drug_list",
    "dci_normalized",
    "status",
    "n_sheet_rows",
    "source_sheet_rows",
    "dci_original_in_sheet",
    "related_entries",
    "remark",
]


@dataclass(frozen=True)
class SheetEntry:
    row: int  # source_sheet_row (registration_number is not unique)
    original: str  # DCI exactly as written in the sheet
    norm: str
    toks: tuple[str, ...]


def normalize(text: str) -> str:
    """Uppercase, strip accents, collapse whitespace. Nothing else."""
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(stripped.upper().split())


def tokens(norm: str) -> tuple[str, ...]:
    return tuple(re.findall(r"[A-Z0-9]+", norm))


def contains_tokens(haystack: tuple[str, ...], needle: tuple[str, ...]) -> bool:
    """True if needle appears as a contiguous run of whole tokens."""
    n = len(needle)
    if n == 0:
        return False
    return any(haystack[i : i + n] == needle for i in range(len(haystack) - n + 1))


def make_entry(row: int, original: str) -> SheetEntry:
    norm = normalize(original)
    return SheetEntry(row=row, original=original, norm=norm, toks=tokens(norm))


def load_nomenclature(
    path: Path, expected_sha256: str | None = NOMENCLATURE_SHA256
) -> tuple[list[SheetEntry], str]:
    """Read configs/nomenclature.csv from bytes and check its SHA-256."""
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise ValueError(
            f"{path}: SHA-256 {digest} differs from expected {expected_sha256}. "
            "A 'yes' must never come from another version of the sheet."
        )
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    fields = reader.fieldnames or []
    for needed in ("dci", "source_sheet_row"):
        if needed not in fields:
            raise ValueError(f"{path}: missing column {needed!r} (found {fields})")
    entries = []
    for rec in reader:
        original = (rec["dci"] or "").strip()
        if original:
            entries.append(make_entry(int(rec["source_sheet_row"]), original))
    return entries, digest


def load_drug_list(path: Path) -> list[tuple[str, str, str, str]]:
    """Read the official list BY POSITION: no, class, DCI, ATC (cols 0-3)."""
    text = path.read_bytes().decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(text, newline="")))
    out = []
    for row in rows[1:]:  # skip header
        if len(row) >= 4 and row[2].strip():
            out.append((row[0].strip(), row[1].strip(), row[2].strip(), row[3].strip()))
    return out


def _result(status, entries, remark, related=()):
    return {
        "status": status,
        "rows": sorted({e.row for e in entries}),
        "originals": sorted({e.original for e in entries}),
        "related": list(related),
        "remark": remark,
    }


def _match_combination(dci_listed: str, entries: list[SheetEntry]) -> dict:
    """Combinations are never matched automatically: candidates only."""
    m = re.search(r"\(([^)]*)\)", dci_listed)
    body = m.group(1) if m else dci_listed
    components = [tokens(normalize(p)) for p in body.split("+")]
    components = [c for c in components if c]
    candidates = [e for e in entries if all(contains_tokens(e.toks, c) for c in components)]
    if candidates:
        return _result(
            "to verify",
            candidates,
            "combination in the list: never auto-matched; sheet entries containing "
            "all components are listed as candidates",
        )
    return _result(
        "no",
        [],
        "combination: no sheet entry contains all components literally; "
        "the sheet may write the combination differently (not excluded)",
    )


def match_drug(dci_listed: str, entries: list[SheetEntry]) -> dict:
    if "+" in dci_listed or "(" in dci_listed:
        return _match_combination(dci_listed, entries)
    norm = normalize(dci_listed)
    needle = tokens(norm)
    exact = [e for e in entries if e.norm == norm]
    longer = [e for e in entries if e.norm != norm and contains_tokens(e.toks, needle)]
    related = sorted({e.original for e in longer})
    if exact:
        originals = sorted({e.original for e in exact})
        if len(originals) > 1:
            return _result(
                "to verify",
                exact,
                "normalized match, but original spellings differ between rows: "
                + " | ".join(originals),
                related,
            )
        remark = "literal match; name present in the sheet (ATC not checked)"
        if related:
            remark += (
                f"; also appears inside {len(related)} longer entries "
                f"(not counted; first {MAX_RELATED} listed)"
            )
        return _result("yes", exact, remark, related)
    if longer:
        return _result(
            "to verify",
            longer,
            "no exact match; name appears inside longer entries "
            "(salt, combination or extra words): decide manually",
        )
    return _result(
        "no",
        [],
        "no literal match and no longer entry contains the name; "
        "synonyms or spelling variants are not excluded",
    )


def header_comments(nomenclature_sha256: str) -> list[str]:
    return [
        f"# source: Ministry nomenclature, downloaded by hand {DOWNLOAD_DATE}",
        f"# source xlsx SHA-256: {SOURCE_XLSX_SHA256} ({SOURCE_XLSX_SIZE} bytes)",
        f"# configs/nomenclature.csv SHA-256: {nomenclature_sha256}",
        "# generated by scripts/match_drug_list.py (literal match, no fuzzy matching)",
        "# status yes = name appears literally in the sheet; ATC is NOT checked",
        "# status no = no literal match; synonyms are not excluded",
        "# read with pd.read_csv(path, comment='#', encoding='utf-8')",
    ]


def build_rows(drugs, entries) -> list[dict]:
    rows = []
    for no, cls, dci, atc in drugs:
        res = match_drug(dci, entries)
        rows.append(
            {
                "drug_no": no,
                "class": cls,
                "atc_indicative": atc,
                "dci_drug_list": dci,
                "dci_normalized": normalize(dci),
                "status": res["status"],
                "n_sheet_rows": len(res["rows"]),
                "source_sheet_rows": ";".join(str(r) for r in res["rows"]),
                "dci_original_in_sheet": " | ".join(res["originals"]),
                "related_entries": " | ".join(res["related"][:MAX_RELATED]),
                "remark": res["remark"],
            }
        )
    return rows


def write_output(path: Path, rows: list[dict], nomenclature_sha256: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        for line in header_comments(nomenclature_sha256):
            fh.write(line + "\n")
        writer = csv.DictWriter(fh, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None, *, expected_sha256: str | None = NOMENCLATURE_SHA256) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--drug-list", type=Path, default=Path("configs/drug_list.csv"))
    parser.add_argument("--nomenclature", type=Path, default=Path("configs/nomenclature.csv"))
    parser.add_argument(
        "--output", type=Path, default=Path("docs/drug_list_nomenclature_match.csv")
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        entries, digest = load_nomenclature(args.nomenclature, expected_sha256)
    except ValueError as exc:
        logger.error("%s", exc)
        return 1
    drugs = load_drug_list(args.drug_list)
    rows = build_rows(drugs, entries)
    write_output(args.output, rows, digest)
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    logger.info("%d drugs, %d sheet entries, result: %s", len(rows), len(entries), counts)
    logger.info("written to %s", args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
