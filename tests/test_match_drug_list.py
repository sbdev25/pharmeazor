"""Tests for scripts/match_drug_list.py (synthetic data only)."""

import csv
import hashlib
import importlib.util
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "match_drug_list.py"
_spec = importlib.util.spec_from_file_location("match_drug_list", SCRIPT)
mdl = importlib.util.module_from_spec(_spec)
sys.modules["match_drug_list"] = mdl
_spec.loader.exec_module(mdl)


def entries(pairs):
    return [mdl.make_entry(row, original) for row, original in pairs]


def test_normalize_strips_accents_case_and_spaces():
    assert mdl.normalize("  Paracétamol\u00a0 ") == "PARACETAMOL"
    assert mdl.normalize("acide acétylsalicylique") == "ACIDE ACETYLSALICYLIQUE"


def test_yes_single_spelling_with_all_rows():
    res = mdl.match_drug("paracétamol", entries([(30, "PARACETAMOL"), (31, "PARACETAMOL")]))
    assert res["status"] == "yes"
    assert res["rows"] == [30, 31]
    assert res["originals"] == ["PARACETAMOL"]


def test_yes_keeps_longer_entries_as_related_only():
    res = mdl.match_drug("paracétamol", entries([(30, "PARACETAMOL"), (32, "PARACETAMOL CODEINE")]))
    assert res["status"] == "yes"
    assert res["rows"] == [30]
    assert res["related"] == ["PARACETAMOL CODEINE"]


def test_spelling_variants_are_to_verify():
    res = mdl.match_drug("amoxicilline", entries([(1, "AMOXICILLINE"), (2, "Amoxicilline")]))
    assert res["status"] == "to verify"
    assert "spellings differ" in res["remark"]


def test_salt_only_is_to_verify_never_yes():
    res = mdl.match_drug("diclofénac", entries([(5, "DICLOFENAC SODIQUE")]))
    assert res["status"] == "to verify"
    assert res["rows"] == [5]
    assert res["originals"] == ["DICLOFENAC SODIQUE"]


def test_whole_tokens_only():
    res = mdl.match_drug("amlodipine", entries([(7, "AMLODIPINEX")]))
    assert res["status"] == "no"


def test_no_match():
    res = mdl.match_drug("ibuprofène", entries([(1, "PARACETAMOL")]))
    assert res["status"] == "no"
    assert res["rows"] == []


def test_combination_is_never_yes():
    res = mdl.match_drug("paracétamol + codéine", entries([(9, "PARACETAMOL CODEINE PHOSPHATE")]))
    assert res["status"] == "to verify"
    res = mdl.match_drug("paracétamol + codéine", entries([(9, "PARACETAMOL")]))
    assert res["status"] == "no"


def test_cotrimoxazole_uses_components_in_parentheses():
    res = mdl.match_drug(
        "cotrimoxazole (sulfaméthoxazole + triméthoprime)",
        entries([(3, "SULFAMETHOXAZOLE TRIMETHOPRIME")]),
    )
    assert res["status"] == "to verify"
    assert res["rows"] == [3]


def test_hash_mismatch_is_refused(tmp_path):
    p = tmp_path / "nomenclature.csv"
    p.write_bytes(b"dci,source_sheet_row\nPARACETAMOL,1\n")
    try:
        mdl.load_nomenclature(p)  # default expected hash
    except ValueError as exc:
        assert "SHA-256" in str(exc)
    else:
        raise AssertionError("hash mismatch must raise")


def test_end_to_end_output(tmp_path):
    nomen = tmp_path / "nomenclature.csv"
    nomen.write_bytes(
        (
            "dci,brand,source_sheet_row\n"
            "PARACETAMOL,DOLIPRANE,30\n"
            "PARACETAMOL,EFFERALGAN,31\n"
            "PARACETAMOL CODEINE,CODOLIPRANE,32\n"
        ).encode("utf-8-sig")
    )
    drugs = tmp_path / "drug_list.csv"
    drugs.write_text(
        "N°,Classe,DCI (nom de la substance),Code ATC (indicatif),"
        "Présent dans la nomenclature algérienne ?,Remarques\n"
        "1,Antalgiques,paracétamol,N02BE01,,\n"
        "2,Antalgiques,ibuprofène,M01AE01,,\n"
        "3,Antalgiques,paracétamol + codéine,N02AA59,,\n",
        encoding="utf-8-sig",
    )
    out = tmp_path / "out.csv"
    digest = hashlib.sha256(nomen.read_bytes()).hexdigest()
    code = mdl.main(
        ["--drug-list", str(drugs), "--nomenclature", str(nomen), "--output", str(out)],
        expected_sha256=digest,
    )
    assert code == 0
    lines = out.read_text(encoding="utf-8").splitlines()
    comments = [ln for ln in lines if ln.startswith("#")]
    assert any(digest in ln for ln in comments)
    assert any(mdl.SOURCE_XLSX_SHA256 in ln for ln in comments)
    rows = list(csv.DictReader([ln for ln in lines if not ln.startswith("#")]))
    assert [r["status"] for r in rows] == ["yes", "no", "to verify"]
    assert rows[0]["source_sheet_rows"] == "30;31"
    assert rows[0]["dci_original_in_sheet"] == "PARACETAMOL"
    assert "PARACETAMOL CODEINE" in rows[0]["related_entries"]
    assert rows[0]["dci_normalized"] == "PARACETAMOL"


def test_main_refuses_wrong_hash(tmp_path):
    nomen = tmp_path / "n.csv"
    nomen.write_bytes(b"dci,source_sheet_row\nPARACETAMOL,1\n")
    drugs = tmp_path / "d.csv"
    drugs.write_text("a,b,c,d,e,f\n1,x,paracétamol,N02,,\n", encoding="utf-8-sig")
    out = tmp_path / "o.csv"
    code = mdl.main(["--drug-list", str(drugs), "--nomenclature", str(nomen), "--output", str(out)])
    assert code == 1
    assert not out.exists()
