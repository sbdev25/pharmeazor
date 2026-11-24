import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "bct_pairs", Path(__file__).resolve().parents[1] / "scripts" / "build_coverage_table.py"
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

ROWS = [
    {"drug_a": "PARACETAMOL", "drug_b": "WARFARIN"},
    {"drug_a": "WARFARIN", "drug_b": "PARACETAMOL"},
    {"drug_a": "PARACETAMOL", "drug_b": "CARBAMAZEPINE"},
]


def test_pair_stored_both_ways_counts_once() -> None:
    assert mod.ansm_pairs(ROWS, "paracetamol") == 2


def test_status_says_distinct_pairs() -> None:
    rows = mod.build(["paracetamol"], {}, {}, ROWS[:2], True)
    ansm = next(r for r in rows if r["source"] == "ansm")
    assert ansm["status"] == "ingested; interactions only; 1 distinct pairs under this name"
