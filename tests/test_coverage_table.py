import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "bct", Path(__file__).resolve().parents[1] / "scripts" / "build_coverage_table.py"
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_ansm_pairs_matches_whole_words_only() -> None:
    rows = [
        {"drug_a": "PARACETAMOL", "drug_b": "X"},
        {"drug_a": "Y", "drug_b": "PARACETAMOLX"},
    ]
    assert mod.ansm_pairs(rows, "paracétamol") == 1


def test_ministry_salt_tier_is_labelled() -> None:
    assert mod.db_status("ministry", ["doc_type=table; salt tier; 3 rows"]) == (
        "ingested (1; salt form)"
    )


def test_missing_source_is_absent_not_guessed() -> None:
    rows = mod.build(["ramipril"], {}, {}, None, False)
    assert all(r["status"] == mod.NO_RECORD for r in rows)


def test_ansm_zero_pairs_is_not_coverage() -> None:
    rows = mod.build(["ramipril"], {}, {}, [{"drug_a": "X", "drug_b": "Y"}], True)
    ansm = next(r for r in rows if r["source"] == "ansm")
    assert ansm["status"] == mod.NO_ANSM_NAME
