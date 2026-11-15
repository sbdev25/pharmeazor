import csv
from pathlib import Path

import pytest

from pharmeazor.normalize.dictionary import (
    build_dictionary,
    normalize_text,
    write_dictionary,
)

NOMEN_HEADER = (
    "row_number,registration_number,code,dci,brand,form,dosage,packaging,"
    "source_sheet_row,source_file,source_sha256\n"
)
LIST_HEADER = "N°,Classe,DCI (nom de la substance),Code ATC (indicatif),Présent,Remarques\n"


def _make_files(tmp_path: Path) -> tuple[Path, Path]:
    nomen = tmp_path / "nomen.csv"
    nomen.write_text(
        NOMEN_HEADER
        + "1,R1,C1,SUBSTANCEA,BRAND  ONE,Comprimé,10 mg,B/10,2,f.xlsx,abc\n"
        + "2,R2,C2,SubstanceA + SubstanceB,Brand Two,Gélule,5 mg,B/20,3,f.xlsx,abc\n"
        + "3,R3,C3,Substancé C,Brand Três,Sirop,1 mg,B/1,4,f.xlsx,abc\n",
        encoding="utf-8",
    )
    dlist = tmp_path / "list.csv"
    dlist.write_text(
        LIST_HEADER + "1,Classe X,SubstanceA,CODE_A,,\n" + "2,Classe Y,SubstanceZ,CODE_Z,,\n",
        encoding="utf-8",
    )
    return nomen, dlist


def test_normalize_text() -> None:
    assert normalize_text("  Étoile  ÀB ") == "etoile ab"
    assert normalize_text("A+B") == "a + b"
    assert normalize_text("Dose 500 mg") == "dose 500 mg"  # digits untouched
    assert normalize_text(None) == ""


def test_exact_match_fills_atc_as_unconfirmed(tmp_path: Path) -> None:
    nomen, dlist = _make_files(tmp_path)
    rows = build_dictionary(nomen, dlist)
    first = rows[0]
    assert first["match_type"] == "exact"
    assert first["atc_code"] == "CODE_A"
    assert first["atc_status"] == "indicative_unconfirmed"
    assert first["brand_original"] == "BRAND  ONE"  # original wording kept
    assert first["brand_normalized"] == "brand one"


def test_combination_gets_no_atc(tmp_path: Path) -> None:
    nomen, dlist = _make_files(tmp_path)
    second = build_dictionary(nomen, dlist)[1]
    assert second["match_type"] == "combination_contains"
    assert second["atc_code"] == ""


def test_unmatched_row_is_flagged_not_guessed(tmp_path: Path) -> None:
    nomen, dlist = _make_files(tmp_path)
    third = build_dictionary(nomen, dlist)[2]
    assert third["match_type"] == "none"
    assert third["atc_code"] == ""


def test_write_and_reread(tmp_path: Path) -> None:
    nomen, dlist = _make_files(tmp_path)
    rows = build_dictionary(nomen, dlist)
    out = tmp_path / "out.csv"
    write_dictionary(rows, out)
    with out.open(encoding="utf-8", newline="") as fh:
        back = list(csv.DictReader(fh))
    assert len(back) == 3
    assert len({r["entry_id"] for r in back}) == 3


REAL_NOMEN = Path("configs/nomenclature.csv")
REAL_LIST = Path("configs/drug_list.csv")


@pytest.mark.skipif(not (REAL_NOMEN.exists() and REAL_LIST.exists()), reason="real files absent")
def test_real_data_invariants() -> None:
    rows = build_dictionary(REAL_NOMEN, REAL_LIST)
    assert len(rows) == 560  # same as nomenclature.csv
    assert len({r["source_sheet_row"] for r in rows}) == len(rows)  # unique key
    for r in rows:
        if r["match_type"] != "exact":
            assert r["atc_code"] == ""
