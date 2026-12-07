import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "fdc", Path(__file__).resolve().parents[1] / "scripts" / "find_disagreement_candidates.py"
)
fdc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fdc)


def _p(pid, doc, src, lvl, sec, text, drug="drugx"):
    return {
        "passage_id": pid,
        "doc_id": doc,
        "source_name": src,
        "authority_level": lvl,
        "section": sec,
        "page": 1,
        "text": text,
        "drug_name": drug,
    }


def test_different_values_same_unit_is_a_candidate():
    ps = [
        _p("a-1", "dA", "anpp", 1, "posology", "Dose : 500 mg toutes les 6 heures"),
        _p("b-1", "dB", "dailymed", 3, "posology", "Dose : 1000 mg every 8 hours"),
    ]
    rows = fdc.find_candidates(ps)
    assert any(r["unit"] == "mg" and r["a_only"] == "500" and r["b_only"] == "1000" for r in rows)


def test_same_source_and_other_sections_ignored():
    same = [
        _p("a-1", "dA", "anpp", 1, "posology", "500 mg"),
        _p("a-2", "dB", "anpp", 1, "posology", "1000 mg"),
    ]
    assert fdc.find_candidates(same) == []
    other = [
        _p("a-1", "dA", "anpp", 1, "indications", "500 mg"),
        _p("b-1", "dB", "dailymed", 3, "indications", "1000 mg"),
    ]
    assert fdc.find_candidates(other) == []


def test_identical_values_not_listed():
    ps = [
        _p("a-1", "dA", "anpp", 1, "posology", "500 mg"),
        _p("b-1", "dB", "dailymed", 3, "posology", "500 mg"),
    ]
    assert fdc.find_candidates(ps) == []


def test_fractions_and_dates_are_ignored():
    ps = [
        _p("a-1", "dA", "anpp", 1, "posology", "TA 150/100 mmHg"),
        _p("b-1", "dB", "dailymed", 3, "posology", "Revised 10/2024"),
    ]
    assert fdc.find_candidates(ps) == []


def test_unlabeled_dailymed_meets_anpp():
    ps = [
        _p("a-1", "dA", "anpp", 1, "posology", "Dose : 500 mg"),
        _p("b-1", "dB", "dailymed", 3, None, "Take 1000 mg"),
    ]
    rows = fdc.find_candidates(ps)
    assert any(r["a_only"] == "500" and r["b_only"] == "1000" for r in rows)
