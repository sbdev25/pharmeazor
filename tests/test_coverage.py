from __future__ import annotations

import importlib.util
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location(
        "build_coverage", ROOT / "eval" / "build_coverage.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules["build_coverage"] = mod
    spec.loader.exec_module(mod)
    return mod


cov = _load()

DRUGS_CSV = (
    "N°,Classe,DCI (nom de la substance),Code ATC (indicatif)\n"
    "1,Classe A,Substance Alpha,X\n"
    "2,Classe B,Substance Béta,Y\n"
)
OV_HEADER = "drug_n,source,status,evidence,date,by\n"


@pytest.fixture
def drugs(tmp_path):
    p = tmp_path / "drugs.csv"
    p.write_text(DRUGS_CSV, encoding="utf-8")
    return cov.load_drugs(p)


def _db(tmp_path, rows):
    db = tmp_path / "t.sqlite"
    con = sqlite3.connect(db)
    con.execute(f"CREATE TABLE {cov.DB_TABLE} ({cov.DB_DRUG_COL} TEXT, {cov.DB_SOURCE_COL} TEXT)")
    con.executemany(f"INSERT INTO {cov.DB_TABLE} VALUES (?, ?)", rows)
    con.commit()
    con.close()
    return db


def _ov(tmp_path, body):
    p = tmp_path / "ov.csv"
    p.write_text(OV_HEADER + body, encoding="utf-8")
    return cov.load_overrides(p)


def test_default_is_not_checked_everywhere(drugs):
    grid = cov.compute_grid(drugs, None, [])
    assert len(grid) == 2 * len(cov.SOURCES)
    assert {c.status for c in grid.values()} == {"not_checked"}


def test_db_rows_become_collected_accent_insensitive(tmp_path, drugs):
    db = _db(tmp_path, [("substance beta", "dzair-pharma"), ("Substance Béta", "dzair-pharma")])
    counts, unmatched = cov.load_db_counts(db, drugs)
    grid = cov.compute_grid(drugs, counts, [])
    assert grid[("2", "dzair_pharma")] == cov.Cell("collected", 2, "2 document(s) in DB")
    assert grid[("1", "dzair_pharma")].status == "not_checked"
    assert not unmatched


def test_unknown_names_are_reported_not_guessed(tmp_path, drugs):
    db = _db(tmp_path, [("Inconnu", "anpp"), ("Substance Alpha", "mystery-site")])
    counts, unmatched = cov.load_db_counts(db, drugs)
    assert sum(counts.values()) == 0
    assert unmatched["drug:Inconnu"] == 1
    assert unmatched["source:mystery-site"] == 1


def test_evidence_is_required(tmp_path):
    with pytest.raises(ValueError, match="evidence"):
        _ov(tmp_path, "1,anpp,not_available,,2026-11-14,M5\n")


def test_unknown_status_and_source_rejected(tmp_path):
    with pytest.raises(ValueError, match="status"):
        _ov(tmp_path, "1,anpp,no,proof,2026-11-14,M5\n")
    with pytest.raises(ValueError, match="source"):
        _ov(tmp_path, "1,nowhere,pending,proof,2026-11-14,M5\n")


def test_override_cannot_contradict_db(tmp_path, drugs):
    db = _db(tmp_path, [("Substance Alpha", "anpp")])
    counts, _ = cov.load_db_counts(db, drugs)
    ov = _ov(tmp_path, "1,anpp,not_available,proof,2026-11-14,M5\n")
    with pytest.raises(ValueError, match="DB has"):
        cov.compute_grid(drugs, counts, ov)


def test_specific_override_beats_wildcard(tmp_path, drugs):
    ov = _ov(
        tmp_path,
        "*,ansm,pending,M4 absent,2026-11-14,M5\n"
        "2,ansm,not_available,checked by hand,2026-11-14,M5\n",
    )
    grid = cov.compute_grid(drugs, None, ov)
    assert grid[("1", "ansm")].status == "pending"
    assert grid[("2", "ansm")].status == "not_available"


def test_render_lists_every_drug_and_status_legend(drugs):
    grid = cov.compute_grid(drugs, None, [])
    md = cov.render(drugs, grid, "test", cov.Counter())
    assert "Substance Alpha" in md and "Substance Béta" in md
    for status in cov.STATUSES:
        assert f"`{status}`" in md


def test_real_files_are_consistent():
    drugs = cov.load_drugs(cov.DRUG_LIST)
    assert len(drugs) == 40
    overrides = cov.load_overrides(cov.STATUS_FILE)
    grid = cov.compute_grid(drugs, None, overrides)
    assert len(grid) == 40 * len(cov.SOURCES)
    assert {c.status for c in grid.values()} <= set(cov.STATUSES)
