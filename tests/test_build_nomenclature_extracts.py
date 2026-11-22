import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "build_nomenclature_extracts",
    Path(__file__).resolve().parents[1] / "scripts" / "build_nomenclature_extracts.py",
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

ROWS = [
    {"dci": "PARACETAMOL", "brand": "A"},
    {"dci": "Paracétamol", "brand": "B"},
    {"dci": "PARACETAMOL/CAFEINE", "brand": "C"},
    {"dci": "BISOPROLOL FUMARATE", "brand": "D"},
    {"dci": "BISOPROLOL FUMARATE/HYDROCHLOROTHIAZIDE", "brand": "E"},
    {"dci": "AMOXICILLINE SODIQUE", "brand": "F"},
]


def test_plain_matches_exact_dci_only() -> None:
    plain, salt, combos = mod.select_rows(ROWS, "paracétamol", set())
    assert [r["brand"] for r in plain] == ["A", "B"]
    assert salt == []
    assert combos == 1


def test_salt_needs_the_allowlist() -> None:
    _, salt, _ = mod.select_rows(ROWS, "bisoprolol", set())
    assert salt == []
    _, salt, combos = mod.select_rows(ROWS, "bisoprolol", {"BISOPROLOL FUMARATE"})
    assert [r["brand"] for r in salt] == ["D"]
    assert combos == 1


def test_held_string_is_not_extracted() -> None:
    plain, salt, _ = mod.select_rows(ROWS, "amoxicilline", set())
    assert plain == [] and salt == []
