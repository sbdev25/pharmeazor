import csv
from pathlib import Path

import pytest

from pharmeazor.ingest_manual import REQUIRED_COLUMNS, build_record, main
from pharmeazor.store.db import connect, count_documents


def html(text: str) -> bytes:
    return f"<html><body><p>{text}</p></body></html>".encode()


def row(file_path: str, **overrides) -> dict[str, str]:
    data = {
        "file_path": file_path,
        "drug": "testdrug",
        "source": "pharmnet",
        "source_url": "https://example.org/x",
        "collected_at": "2026-11-17",
        "language": "fr",
        "authority_level": "4",
        "format": "html",
        "source_version": "",
        "doc_type": "leaflet",
        "notes": "",
    }
    data.update(overrides)
    return data


def write_manifest(path: Path, rows: list[dict[str, str]], columns=REQUIRED_COLUMNS) -> None:
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(columns), extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def run(tmp_path: Path, manifest: Path) -> int:
    return main(
        [
            str(manifest),
            "--db",
            str(tmp_path / "t.sqlite"),
            "--data-dir",
            str(tmp_path / "data"),
            "--base-dir",
            str(tmp_path),
        ]
    )


def db_count(tmp_path: Path) -> int:
    with connect(tmp_path / "t.sqlite") as conn:
        return count_documents(conn)


def test_second_run_adds_nothing(tmp_path, capsys):
    (tmp_path / "a.html").write_bytes(html("Indications: premier document"))
    (tmp_path / "b.html").write_bytes(html("Indications: second document"))
    manifest = tmp_path / "m.csv"
    write_manifest(manifest, [row("a.html"), row("b.html")])

    assert run(tmp_path, manifest) == 0
    assert "new=2 duplicate=0 failed=0" in capsys.readouterr().out
    assert db_count(tmp_path) == 2

    assert run(tmp_path, manifest) == 0
    assert "new=0 duplicate=2 failed=0" in capsys.readouterr().out
    assert db_count(tmp_path) == 2


def test_missing_file_is_reported_without_crash(tmp_path, capsys):
    (tmp_path / "a.html").write_bytes(html("Indications: seul document"))
    manifest = tmp_path / "m.csv"
    write_manifest(manifest, [row("absent.html"), row("a.html")])

    assert run(tmp_path, manifest) == 1
    out = capsys.readouterr().out
    assert "file not found" in out
    assert "new=1 duplicate=0 failed=1" in out
    assert db_count(tmp_path) == 1


def test_bad_doc_type_fails_the_row_only(tmp_path):
    (tmp_path / "a.html").write_bytes(html("Contenu"))
    manifest = tmp_path / "m.csv"
    write_manifest(manifest, [row("a.html", doc_type="brochure")])
    assert run(tmp_path, manifest) == 1
    assert db_count(tmp_path) == 0


def test_missing_column_exits_2(tmp_path):
    manifest = tmp_path / "m.csv"
    write_manifest(manifest, [row("a.html")], columns=REQUIRED_COLUMNS[:-1])
    assert run(tmp_path, manifest) == 2


def test_build_record_maps_fields():
    rec = build_record(
        row(
            "a.pdf",
            source="ansm",
            authority_level="3",
            format="table",
            source_version="ANSM Thésaurus, version 15 Sept 2023",
            doc_type="combined",
            notes="saisi à la main",
        )
    )
    assert rec.source_name == "ansm"
    assert rec.authority_level == 3
    assert rec.robots_status == "manual"
    assert rec.source_version == "ANSM Thésaurus, version 15 Sept 2023"
    assert rec.license_notes == "doc_type=combined; saisi à la main"


def test_build_record_empty_version_is_none():
    assert build_record(row("a.html")).source_version is None


def test_build_record_rejects_bad_language():
    with pytest.raises(ValueError):
        build_record(row("a.html", language="de"))
