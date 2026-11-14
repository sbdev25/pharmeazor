# src/pharmeazor/convert/nomenclature.py
"""Parse the ministry nomenclature .xlsx into a clean table (original wording kept)."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)

EXPECTED = [
    "N",
    "N°ENREGISTREMENT",
    "CODE",
    "DENOMINATION COMMUNE INTERNATIONALE",
    "NOM DE MARQUE",
    "FORME",
    "DOSAGE",
    "CONDITIONNEMENT",
]
RENAME = {
    "N": "row_number",
    "N°ENREGISTREMENT": "registration_number",
    "CODE": "code",
    "DENOMINATION COMMUNE INTERNATIONALE": "dci",
    "NOM DE MARQUE": "brand",
    "FORME": "form",
    "DOSAGE": "dosage",
    "CONDITIONNEMENT": "packaging",
}


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def find_header_row(raw: pd.DataFrame, expected_first: str = "N°ENREGISTREMENT") -> int:
    """Return the index of the row that contains the header cell."""
    for i, row in raw.iterrows():
        if expected_first in [str(v).strip() for v in row.tolist()]:
            return int(i)
    raise ValueError(f"header row with {expected_first!r} not found")


def parse_nomenclature(path: Path) -> pd.DataFrame:
    raw = pd.read_excel(path, header=None, dtype=str)
    h = find_header_row(raw)
    df = raw.iloc[h + 1 :].copy()
    df.columns = [str(c).strip() for c in raw.iloc[h].tolist()]
    missing = [c for c in EXPECTED if c not in df.columns]
    if missing:
        raise ValueError(f"missing columns: {missing}")
    df = df[EXPECTED].dropna(how="all")
    for col in EXPECTED:
        df[col] = df[col].astype("string").str.strip()
    df = df.rename(columns=RENAME).reset_index(drop=True)
    df["source_sheet_row"] = df.index + h + 2  # 1-based Excel row number
    df["source_file"] = path.name
    df["source_sha256"] = sha256_of(path)
    log.info("parsed %d rows from %s", len(df), path.name)
    return df


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    src = Path("data/raw/nomenclature/liste-des-medicaments-enrgistres-2025.xlsx")
    out = Path("data/raw/nomenclature/nomenclature.csv")
    df = parse_nomenclature(src)
    df.to_csv(out, index=False, encoding="utf-8-sig")
    log.info("written %s (%d rows, %d columns)", out, len(df), df.shape[1])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
