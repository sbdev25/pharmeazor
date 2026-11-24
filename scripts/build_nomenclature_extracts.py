"""Build per-drug extracts of configs/nomenclature.csv (level 2, case 3: study only).

Plain tier: DCI equals the pilot DCI after case/accent folding.
Salt tier: DCI string is on the explicit allow-list with status "include".
Rows containing "/" are never extracted; they are only counted.
Original cell text is kept as written (no normalisation of values).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import unicodedata
from pathlib import Path


def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(text.casefold().split())


def read_csv(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def select_rows(
    nom: list[dict[str, str]], drug: str, allowed: set[str]
) -> tuple[list[dict[str, str]], list[dict[str, str]], int]:
    """Return (plain rows, salt rows, number of combination rows)."""
    target = fold(drug)
    plain, salt, combos = [], [], 0
    for row in nom:
        dci = row["dci"]
        if "/" in dci:
            if target in fold(dci):
                combos += 1
            continue
        if fold(dci) == target:
            plain.append(row)
        elif dci in allowed:
            salt.append(row)
    return plain, salt, combos


def write_extract(path: Path, rows: list[dict[str, str]], fields: list[str]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--nomenclature", default="configs/nomenclature.csv")
    parser.add_argument("--pilot", default="configs/pilot_set.csv")
    parser.add_argument("--allowlist", default="configs/nomenclature_salt_allowlist.csv")
    parser.add_argument("--out", default="data/manual/nomenclature")
    parser.add_argument("--only", help="build one drug only (scratch test)")
    args = parser.parse_args()

    nom = read_csv(Path(args.nomenclature))
    fields = list(nom[0].keys())
    allow: dict[str, set[str]] = {}
    for item in read_csv(Path(args.allowlist)):
        if item["status"] == "include":
            allow.setdefault(item["drug"], set()).add(item["dci_string"])

    out = Path(args.out)
    report = []
    for pilot in read_csv(Path(args.pilot)):
        if pilot["role"] != "pilot":
            continue
        drug = pilot["dci_drug_list"]
        if args.only and fold(drug) != fold(args.only):
            continue
        plain, salt, combos = select_rows(nom, drug, allow.get(drug, set()))
        for tier, rows in (("plain", plain), ("salt", salt)):
            sha = ""
            if rows:
                name = f"{fold(drug).replace(' ', '_')}_{tier}.csv"
                sha = write_extract(out / name, rows, fields)
            report.append((drug, tier, len(rows), sha))
        report.append((drug, "combinations_not_extracted", combos, ""))
    for drug, tier, n, sha in report:
        print(f"{drug}\t{tier}\t{n}\t{sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
