"""Sanity checks for configs/drug_list.csv (teacher's official list of 40)."""

import csv
import re
from collections import Counter
from pathlib import Path

CSV_PATH = Path(__file__).resolve().parents[1] / "configs" / "drug_list.csv"
EXPECTED_COLUMNS = [
    "N°",
    "Classe",
    "DCI (nom de la substance)",
    "Code ATC (indicatif)",
    "Présent dans la nomenclature algérienne ?",
    "Remarques",
]
# Filled later by the team from cited sources, never from memory.
OPTIONAL_COLUMNS = {"Présent dans la nomenclature algérienne ?", "Remarques"}
EXPECTED_CLASS_COUNTS = {
    "Antalgiques et anti-inflammatoires": 12,
    "Antibiotiques": 14,
    "Antihypertenseurs": 14,
}
ATC_PATTERN = re.compile(r"^[A-Z]\d{2}[A-Z]{2}\d{2}$")


def load_rows() -> list[dict[str, str]]:
    with CSV_PATH.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_header():
    with CSV_PATH.open(encoding="utf-8", newline="") as f:
        assert next(csv.reader(f)) == EXPECTED_COLUMNS


def test_exactly_40_drugs():
    assert len(load_rows()) == 40


def test_numbers_and_dci_unique():
    rows = load_rows()
    assert [r["N°"] for r in rows] == [str(i) for i in range(1, 41)]
    dcis = [r["DCI (nom de la substance)"].lower() for r in rows]
    assert len(set(dcis)) == len(dcis)


def test_class_counts():
    counts = Counter(r["Classe"] for r in load_rows())
    assert dict(counts) == EXPECTED_CLASS_COUNTS


def test_atc_format():
    for r in load_rows():
        assert ATC_PATTERN.match(r["Code ATC (indicatif)"]), r


def test_required_cells_filled():
    for r in load_rows():
        for col, value in r.items():
            if col not in OPTIONAL_COLUMNS:
                assert value.strip(), (col, r)
