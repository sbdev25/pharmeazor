"""Tests for scripts/build_coverage.py on synthetic data."""

import importlib.util
import sqlite3
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_coverage.py"
_spec = importlib.util.spec_from_file_location("build_coverage", SCRIPT)
cov = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cov)

SOURCES = [
    {"key": "anpp", "label": "ANPP", "authority_level": 1, "kind": "manifest"},
    {"key": "nomenclature", "label": "Nomenclature", "authority_level": 2, "kind": "nomenclature"},
    {"key": "ansm", "label": "ANSM", "authority_level": 3, "kind": "table"},
    {"key": "pharmnet", "label": "Pharm'Net", "authority_level": 4, "kind": "manifest"},
]


def man(drug, source, url, notes=""):
    return {"drug": drug, "source": source, "source_url": url, "format": "pdf-text", "notes": notes}


def groups_of(*rows):
    groups = {}
    for r in rows:
        groups.setdefault((cov.fold(r["drug"]), r["source"]), []).append(r)
    return groups


def build(groups=None, manual=None, nom=None, db=None):
    return cov.build_rows(groups or {}, manual or {}, nom or [], db, SOURCES)


def pick(rows, drug, source):
    return next(r for r in rows if r["drug"] == drug and r["source"] == source)


def test_hold_is_detected_but_not_inside_other_words():
    assert cov.on_hold({"notes": "HOLD (M1 review): do not ingest"})
    assert not cov.on_hold({"notes": "threshold of detection"})
    assert not cov.on_hold({"notes": ""})


def test_manifest_without_database_is_pending():
    g = groups_of(man("paracétamol", "anpp", "u1"), man("paracétamol", "anpp", "u2"))
    r = pick(build(g), "paracétamol", "anpp")
    assert (r["found"], r["n_found"], r["ingested"]) == ("found", 2, "pending")


def test_database_confirms_ingestion():
    g = groups_of(man("paracétamol", "anpp", "u1"), man("paracétamol", "anpp", "u2"))
    r = pick(build(g, db={"u1", "u2"}), "paracétamol", "anpp")
    assert (r["ingested"], r["n_ingested"]) == ("yes", 2)
    assert pick(build(g, db={"u1"}), "paracétamol", "anpp")["ingested"] == "pending"


def test_all_rows_on_hold_means_not_ingested():
    g = groups_of(man("ramipril", "pharmnet", "u1", "HOLD (M1 review)"))
    assert pick(build(g), "ramipril", "pharmnet")["ingested"] == "no"


def test_manual_fact_and_default():
    manual = {("clarithromycine", "anpp"): {"found": cov.NONE_FOUND, "note": "0 results"}}
    rows = build(manual=manual)
    r = pick(rows, "clarithromycine", "anpp")
    assert (r["found"], r["n_found"], r["ingested"]) == (cov.NONE_FOUND, 0, "no")
    assert pick(rows, "valsartan", "pharmnet")["found"] == "not checked"


def test_manual_conflict_with_manifest_is_an_error():
    manual = {("ramipril", "anpp"): {"found": cov.NONE_FOUND, "note": ""}}
    with pytest.raises(SystemExit):
        build(groups_of(man("ramipril", "anpp", "u1")), manual)


def test_nomenclature_exact_versus_longer_form():
    nom = [
        {"dci": "PARACETAMOL", "brand": "D1"},
        {"dci": "PARACETAMOL", "brand": "D2"},
        {"dci": "BISOPROLOL FUMARATE", "brand": "B1"},
    ]
    rows = build(nom=nom)
    r = pick(rows, "paracétamol", "nomenclature")
    assert (r["found"], r["n_found"]) == ("literal match", 2)
    r = pick(rows, "bisoprolol", "nomenclature")
    assert (r["found"], r["n_found"], r["ingested"]) == ("longer forms only (to verify)", 0, "no")


def test_table_source_is_never_ingested():
    r = pick(build(), "paracétamol", "ansm")
    assert (r["found"], r["ingested"]) == ("table (not per drug)", "no")


def test_missing_database_does_not_crash(tmp_path, capsys):
    assert cov.read_db_urls(None) is None
    assert cov.read_db_urls(tmp_path / "nope.sqlite") is None
    assert capsys.readouterr().out.count("db not found, ingest status = pending") == 2
    assert not (tmp_path / "nope.sqlite").exists()


def test_database_is_read_only(tmp_path):
    path = tmp_path / "docs.sqlite"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE documents (doc_id TEXT, source_url TEXT)")
    conn.execute("INSERT INTO documents VALUES ('d1', 'u1'), ('d2', 'u2')")
    conn.commit()
    conn.close()
    assert cov.read_db_urls(path) == {"u1", "u2"}


def test_database_without_documents_table_is_treated_as_not_found(tmp_path, capsys):
    path = tmp_path / "empty.sqlite"
    sqlite3.connect(path).close()
    assert cov.read_db_urls(path) is None
    assert "db not found" in capsys.readouterr().out


def test_unknown_source_is_an_error():
    g = groups_of(man("paracétamol", "newsite", "u1"))
    with pytest.raises(SystemExit):
        cov.check_source_keys(g, {}, SOURCES)


def test_manual_file_accepts_only_none_found_by_hand(tmp_path):
    path = tmp_path / "manual.csv"
    path.write_text(
        "drug,source,found,checked_by,checked_on,note\n"
        "valsartan,anpp,combinations only,M2,2026-11-15,x\n",
        encoding="utf-8",
    )
    with pytest.raises(SystemExit):
        cov.read_manual(path)
