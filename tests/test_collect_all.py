from datetime import UTC, datetime

import pytest

from pharmeazor import collect_all
from pharmeazor.store.db import connect, count_documents
from pharmeazor.store.models import DocumentRecord

DRUGS = ["DRUG_A", "DRUG_B", "DRUG_C"]


def _run(tmp_path, drugs=DRUGS, sources=("fake",), **kw):
    return collect_all.run(
        list(sources), drugs, tmp_path / "db.sqlite", tmp_path / "data", retry_wait=0, **kw
    )


def test_replay_adds_zero_new_documents(tmp_path):
    first = _run(tmp_path)
    assert first.new == 2 * len(DRUGS)
    assert first.duplicate == 0 and first.ok
    with connect(tmp_path / "db.sqlite") as conn:
        count_after_first = count_documents(conn)

    second = _run(tmp_path)
    assert second.new == 0
    assert second.duplicate == 2 * len(DRUGS)
    assert second.ok
    with connect(tmp_path / "db.sqlite") as conn:
        assert count_documents(conn) == count_after_first == 2 * len(DRUGS)


def test_read_drugs_dedupes_and_skips_empty(tmp_path):
    f = tmp_path / "d.csv"
    f.write_text("N,DCI\n1,AAA\n2,\n3,BBB\n4,AAA\n", encoding="utf-8")
    assert collect_all.read_drugs(f, "DCI") == ["AAA", "BBB"]


def test_read_drugs_missing_column(tmp_path):
    f = tmp_path / "d.csv"
    f.write_text("N,NAME\n1,AAA\n", encoding="utf-8")
    with pytest.raises(ValueError):
        collect_all.read_drugs(f, "DCI")


def test_retry_then_success(tmp_path, monkeypatch):
    calls = {"n": 0}

    def flaky(drug):
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("temporary")
        return collect_all.fake.collect(drug)

    monkeypatch.setitem(collect_all.REGISTRY, "flaky", flaky)
    summary = _run(tmp_path, drugs=["DRUG_A"], sources=("flaky",))
    assert calls["n"] == 3
    assert summary.new == 2 and summary.collect_errors == 0


def test_collect_error_is_counted_and_run_continues(tmp_path, monkeypatch):
    def broken(drug):
        if drug == "DRUG_B":
            raise RuntimeError("always fails")
        return collect_all.fake.collect(drug)

    monkeypatch.setitem(collect_all.REGISTRY, "broken", broken)
    summary = _run(tmp_path, sources=("broken",))
    assert summary.collect_errors == 1
    assert summary.new == 4
    assert not summary.ok


def test_failed_ingest_is_counted(tmp_path, monkeypatch):
    def empty_doc(drug):
        record = DocumentRecord(
            drug_name=drug,
            source_name="fake",
            source_url="fake://empty",
            collected_at=datetime.now(UTC),
            language="en",
            authority_level=4,
            format="html",
            robots_status="manual",
        )
        return [(b"", record)]

    monkeypatch.setitem(collect_all.REGISTRY, "empty", empty_doc)
    summary = _run(tmp_path, drugs=["DRUG_A"], sources=("empty",))
    assert summary.failed == 1 and summary.new == 0


def test_main_exit_codes(tmp_path):
    f = tmp_path / "d.csv"
    f.write_text("N,DCI\n1,DRUG_A\n2,DRUG_B\n", encoding="utf-8")
    args = [
        "--sources", "fake",
        "--drugs-file", str(f),
        "--drug-column", "DCI",
        "--db", str(tmp_path / "db.sqlite"),
        "--data-dir", str(tmp_path / "data"),
    ]  # fmt: skip
    assert collect_all.main(args) == 0
    assert collect_all.main(args) == 0  # replay


def test_main_default_column_matches_real_header(tmp_path):
    f = tmp_path / "d.csv"
    f.write_text(
        "N°,Classe,DCI (nom de la substance),Code ATC (indicatif)\n1,Classe A,DRUG_A,\n",
        encoding="utf-8",
    )
    args = [
        "--sources", "fake",
        "--drugs-file", str(f),
        "--db", str(tmp_path / "db.sqlite"),
        "--data-dir", str(tmp_path / "data"),
    ]  # fmt: skip
    assert collect_all.main(args) == 0
