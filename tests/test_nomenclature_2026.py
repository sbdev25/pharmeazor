# tests/test_nomenclature_2026.py
"""Tests for the 2026 nomenclature layout (synthetic data, no real drug facts)."""

from pathlib import Path

import pandas as pd
import pytest
from openpyxl import Workbook

from pharmeazor.convert.nomenclature import parse_nomenclature

OLD_COLUMNS = [
    "row_number",
    "registration_number",
    "code",
    "dci",
    "brand",
    "form",
    "dosage",
    "packaging",
    "source_sheet_row",
    "source_file",
    "source_sha256",
]
CORE_HEADER = [
    "N°ENREGISTREMENT",
    "CODE",
    "DENOMINATION COMMUNE INTERNATIONALE",
    "NOM DE MARQUE",
    "FORME",
    "DOSAGE",
    "CONDITIONNEMENT",
]
NEW_HEADER = (
    ["N°"]
    + CORE_HEADER
    + [
        "LISTE",
        "P1",
        "P2",
        "OBS",
        "LABORATOIRES DETENTEUR DE LA DECISION D'ENREGISTREMENT",
        "PAYS DU LABORATOIRE DETENTEUR DE LA DECISION D'ENREGISTREMENT",
        "DATE D'ENREGISTREMENT INITIAL ",
        "DATE D'ENREGISTREMENT  FINAL",
        "TYPE",
        "STATUT",
        "DUREE DE STABILITE",
    ]
)


def _write(path: Path, header: list[str], rows: list[list], header_row: int) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Nomenclature Aout 2026"
    ws.cell(row=2, column=1, value="TITLE LINE")
    for j, name in enumerate(header, start=1):
        ws.cell(row=header_row, column=j, value=name)
    for i, row in enumerate(rows, start=header_row + 1):
        for j, value in enumerate(row, start=1):
            if value is not None:
                ws.cell(row=i, column=j, value=value)
    wb.save(path)


NEW_ROWS = [
    ["1", "REG-0001", "C1", "TESTDCI ONE", "TESTBRAND A", "COMP.", "10MG", "B/10 ",
     "LISTE I ", "HOP", "OFF", None, "TESTLAB", "TESTLAND", "1/31/1999",
     "1/31/2004", " RE", "I ", "STAB1"],
    [None] * 19,
    ["3", "REG-0003", "C3", "TESTDCI THREE", "TESTBRAND C", "GEL", "5%", "TUBE",
     "Liste II", "HOP", None, "note", "TESTLAB2", "TESTLAND2", "2/2/2000",
     "2/2/2005", "GE", "F", "STAB2"],
]  # fmt: skip


def test_parse_2026_layout(tmp_path: Path) -> None:
    src = tmp_path / "new.xlsx"
    _write(src, NEW_HEADER, NEW_ROWS, header_row=16)
    df = parse_nomenclature(src)
    assert len(df) == 2
    assert list(df.columns[:11]) == OLD_COLUMNS
    assert df.loc[0, "registration_number"] == "REG-0001"
    assert df.loc[0, "packaging"] == "B/10"
    assert df.loc[0, "list_class"] == "LISTE I"
    assert df.loc[0, "type"] == "RE"
    assert df.loc[0, "status"] == "I"
    assert df.loc[0, "registration_date_final"] == "1/31/2004"
    assert df.loc[1, "list_class"] == "Liste II"  # spelling kept, not corrected
    assert pd.isna(df.loc[1, "p2"])
    assert df["source_sheet"].tolist() == ["Nomenclature Aout 2026"] * 2


def test_source_sheet_row_survives_a_blank_row(tmp_path: Path) -> None:
    src = tmp_path / "new.xlsx"
    _write(src, NEW_HEADER, NEW_ROWS, header_row=16)
    df = parse_nomenclature(src)
    assert df["source_sheet_row"].tolist() == [17, 19]


def test_old_layout_still_parses(tmp_path: Path) -> None:
    src = tmp_path / "old.xlsx"
    rows = [["1", "REG-0001", "C1", "TESTDCI ONE", "TESTBRAND A", "COMP.", "10MG", "B/10"]]
    _write(src, ["N"] + CORE_HEADER, rows, header_row=17)
    df = parse_nomenclature(src)
    assert len(df) == 1
    assert list(df.columns[:11]) == OLD_COLUMNS
    assert df.loc[0, "source_sheet_row"] == 18
    assert df["status"].isna().all()
    assert df["list_class"].isna().all()


def test_missing_required_column_raises(tmp_path: Path) -> None:
    src = tmp_path / "bad.xlsx"
    header = [h for h in NEW_HEADER if h != "DOSAGE"]
    _write(src, header, [], header_row=16)
    with pytest.raises(ValueError, match="missing columns"):
        parse_nomenclature(src)
