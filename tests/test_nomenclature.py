# tests/test_nomenclature.py
import pandas as pd
import pytest

from pharmeazor.convert import nomenclature as nm


def make_xlsx(tmp_path, rows):
    p = tmp_path / "n.xlsx"
    pd.DataFrame(rows).to_excel(p, header=False, index=False)
    return p


HEADER = nm.EXPECTED


def test_parses_after_header_and_keeps_wording(tmp_path):
    rows = [
        ["REPUBLIQUE", None, None, None, None, None, None, None],
        [None] * 8,
        HEADER,
        ["1", "352/01 A 003/06/22", "01 A 003", "CETIRIZINE", "ARTIZ", "COMPRIME", "10MG", "B/10"],
        ["2", "x/2", "01 A 005", "dihydratE", "TOFATINIB", "PELLICULEA", "11MG", "B/28"],
    ]
    df = nm.parse_nomenclature(make_xlsx(tmp_path, rows))
    assert list(df["brand"]) == ["ARTIZ", "TOFATINIB"]
    assert df.loc[1, "dci"] == "dihydratE"  # wording not corrected
    assert df.loc[1, "form"] == "PELLICULEA"
    assert df.loc[0, "source_sheet_row"] == 4
    assert df["source_sha256"].nunique() == 1


def test_multiline_dosage_preserved(tmp_path):
    dos = "100 ml\nNaCl 27g"
    rows = [HEADER, ["1", "a", "b", "c", "d", "e", dos, "f"]]
    df = nm.parse_nomenclature(make_xlsx(tmp_path, rows))
    assert df.loc[0, "dosage"] == dos


def test_missing_header_raises(tmp_path):
    with pytest.raises(ValueError):
        nm.parse_nomenclature(make_xlsx(tmp_path, [["a", "b"], ["c", "d"]]))


def test_missing_column_raises(tmp_path):
    rows = [HEADER[:-1], ["1", "a", "b", "c", "d", "e", "f"]]
    with pytest.raises(ValueError):
        nm.parse_nomenclature(make_xlsx(tmp_path, rows))
