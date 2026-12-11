# src/pharmeazor/convert/nomenclature.py
"""Parse the ministry nomenclature .xlsx into a clean table (original wording kept).

Handles the 2025 list (one sheet, 8 columns) and the national nomenclature of
August 2026 (first sheet, 19 named columns). Cell text is kept as in the source:
only leading and trailing whitespace is removed. Codes such as STATUT or TYPE are
not interpreted, and dates are not parsed.
"""

from __future__ import annotations

import argparse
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
# The first header cell is "N" in the 2025 file and "N°" in the 2026 file.
ROW_NUMBER_ALIASES = ("N", "N\u00b0", "N\u00ba")
# Columns present only in the 2026 file. Missing ones are filled with NA.
OPTIONAL_RENAME = {
    "LISTE": "list_class",
    "P1": "p1",
    "P2": "p2",
    "OBS": "obs",
    "LABORATOIRES DETENTEUR DE LA DECISION D'ENREGISTREMENT": "holder",
    "PAYS DU LABORATOIRE DETENTEUR DE LA DECISION D'ENREGISTREMENT": "holder_country",
    "DATE D'ENREGISTREMENT INITIAL": "registration_date_initial",
    "DATE D'ENREGISTREMENT FINAL": "registration_date_final",
    "TYPE": "type",
    "STATUT": "status",
    "DUREE DE STABILITE": "stability_duration",
}
DEFAULT_SRC = Path("data/raw/nomenclature/clean_NOMENCLATURE.VERSION.AOUT_.2026-.xlsx")
DEFAULT_OUT = Path("data/raw/nomenclature/nomenclature.csv")


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _clean_header(value: object) -> str:
    """Strip a header cell and collapse repeated spaces (names only)."""
    return " ".join(str(value).split())


def find_header_row(raw: pd.DataFrame, expected_first: str = "N°ENREGISTREMENT") -> int:
    """Return the index of the row that contains the header cell."""
    for i, row in raw.iterrows():
        if expected_first in [str(v).strip() for v in row.tolist()]:
            return int(i)
    raise ValueError(f"header row with {expected_first!r} not found")


def parse_nomenclature(path: Path, sheet: int | str = 0) -> pd.DataFrame:
    with pd.ExcelFile(path) as xl:
        sheet_name = xl.sheet_names[sheet] if isinstance(sheet, int) else sheet
        raw = xl.parse(sheet_name, header=None, dtype=str)
    h = find_header_row(raw)
    names = [_clean_header(c) for c in raw.iloc[h].tolist()]
    names = ["N" if n in ROW_NUMBER_ALIASES else n for n in names]
    position: dict[str, int] = {}
    for i, name in enumerate(names):
        position.setdefault(name, i)
    missing = [c for c in EXPECTED if c not in position]
    if missing:
        raise ValueError(f"missing columns: {missing}")

    body = raw.iloc[h + 1 :]
    core = body.iloc[:, [position[c] for c in EXPECTED]].copy()
    core.columns = EXPECTED
    core = core.dropna(how="all")
    kept = core.index
    for col in EXPECTED:
        core[col] = core[col].astype("string").str.strip()
    df = core.rename(columns=RENAME)
    df["source_sheet_row"] = kept + 1  # 1-based Excel row number
    df = df.reset_index(drop=True)
    df["source_file"] = path.name
    df["source_sha256"] = sha256_of(path)
    df["source_sheet"] = sheet_name
    for source_name, out_name in OPTIONAL_RENAME.items():
        if source_name in position:
            values = body.iloc[:, position[source_name]].loc[kept]
            df[out_name] = values.astype("string").str.strip().reset_index(drop=True)
        else:
            df[out_name] = pd.Series([pd.NA] * len(df), dtype="string")
    log.info("parsed %d rows from %s [%s]", len(df), path.name, sheet_name)
    return df


def _sheet_arg(value: str) -> int | str:
    return int(value) if value.isdigit() else value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Parse the MIPH nomenclature xlsx.")
    parser.add_argument("--src", type=Path, default=DEFAULT_SRC)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--sheet", type=_sheet_arg, default=0)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    df = parse_nomenclature(args.src, args.sheet)
    df.to_csv(args.out, index=False, encoding="utf-8-sig")
    log.info("written %s (%d rows, %d columns)", args.out, len(df), df.shape[1])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
