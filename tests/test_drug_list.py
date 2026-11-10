"""Sanity checks for the provisional drug list."""
import csv
from pathlib import Path

CSV_PATH = Path(__file__).resolve().parents[1] / "configs" / "drug_list.csv"
EXPECTED_COLUMNS = [
    "drug_id", "drug_name", "dci", "atc_code",
    "class", "form", "dosage", "status",
]
# Filled later from cited sources (nomenclature, ANSM...), never from memory.
OPTIONAL_COLUMNS = {"atc_code", "form", "dosage"}
CLASSES = {"analgesic_antiinflammatory", "antibiotic", "antihypertensive"}


def load_rows() -> list[dict[str, str]]:
    with CSV_PATH.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_header():
    with CSV_PATH.open(encoding="utf-8", newline="") as f:
        assert next(csv.reader(f)) == EXPECTED_COLUMNS


def test_size_in_scope():
    assert 30 <= len(load_rows()) <= 50


def test_ids_and_names_unique():
    rows = load_rows()
    assert len({r["drug_id"] for r in rows}) == len(rows)
    assert len({r["dci"].lower() for r in rows}) == len(rows)


def test_classes_valid_and_all_present():
    assert {r["class"] for r in load_rows()} == CLASSES


def test_required_cells_filled_and_provisional():
    for r in load_rows():
        for col, value in r.items():
            if col not in OPTIONAL_COLUMNS:
                assert value.strip(), (col, r)
        assert r["status"] == "PROVISIONAL"