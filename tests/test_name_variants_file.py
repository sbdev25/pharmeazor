# tests/test_name_variants_file.py
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).parents[1]
VARIANTS = ROOT / "eval" / "name_variants.csv"
NOMENCLATURE = ROOT / "configs" / "nomenclature.csv"
# The variants were built from this version of the register (source_sha256 column of its rows).
SOURCE_SHA256 = "950617aaf9fc1417be4fd9624a7f880c6aa753d91cbfa8d903a9646969c65dee"

pytestmark = pytest.mark.skipif(
    not (VARIANTS.exists() and NOMENCLATURE.exists()),
    reason="variants or nomenclature file missing",
)


def test_every_row_matches_the_nomenclature_exactly():
    variants = pd.read_csv(VARIANTS, dtype=str).fillna("")
    nomenclature = pd.read_csv(NOMENCLATURE, dtype=str).fillna("")
    sha = nomenclature["source_sha256"].iloc[0] if "source_sha256" in nomenclature.columns else ""
    if sha != SOURCE_SHA256:
        pytest.skip(
            "configs/nomenclature.csv is not the register version the variants were built from"
        )
    assert len(variants) >= 40
    problems = []
    for i, row in variants.iterrows():
        sheets = [s for s in row["source_sheet_rows"].split(";") if s]
        numbers = [x for x in row["row_numbers"].split(";") if x]
        rows = nomenclature[nomenclature["source_sheet_row"].isin(sheets)]
        if len(sheets) != len(numbers) or list(rows["row_number"]) != numbers:
            problems.append((i, row["variant_text"], "keys"))
        if row["variant_type"] in ("ambiguous", "not_found"):
            continue
        if set(rows["dci"]) != set(row["expected_dci"].split(";")):
            problems.append((i, row["variant_text"], "dci"))
        if row["expected_brand"] and (rows["brand"] != row["expected_brand"]).any():
            problems.append((i, row["variant_text"], "brand"))
        if not row["expected_brand"]:
            all_rows = nomenclature.loc[
                nomenclature["dci"] == row["expected_dci"], "source_sheet_row"
            ]
            if set(sheets) != set(all_rows):
                problems.append((i, row["variant_text"], "dci rows incomplete"))
    assert problems == []
