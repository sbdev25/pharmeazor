import csv
from datetime import datetime
from pathlib import Path

import pytest

from pharmeazor.collect import pharmnet
from pharmeazor.ingest_manual import REQUIRED_COLUMNS, build_record


def row(file_path: str, drug: str, **overrides) -> dict[str, str]:
    data = {
        "file_path": file_path,
        "drug": drug,
        "source": "pharmnet",
        "source_url": "https://example.org/fictional-page",
        "collected_at": "2026-11-17",
        "language": "fr",
        "authority_level": "4",
        "format": "pdf-text",
        "source_version": "",
        "doc_type": "leaflet",
        "notes": "fictional test document",
    }
    data.update(overrides)
    return data


def write_manifest(path: Path, rows: list[dict[str, str]]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(REQUIRED_COLUMNS))
        writer.writeheader()
        writer.writerows(rows)


@pytest.fixture
def saved(tmp_path):
    (tmp_path / "a.pdf").write_bytes(b"fictional bytes A")
    (tmp_path / "b.pdf").write_bytes(b"fictional bytes B")
    (tmp_path / "c.pdf").write_bytes(b"fictional bytes C")
    (tmp_path / "d.pdf").write_bytes(b"fictional bytes D")
    (tmp_path / "e.pdf").write_bytes(b"fictional bytes E")
    manifest = tmp_path / "manifest.csv"
    write_manifest(
        manifest,
        [
            row("a.pdf", "paracétamol"),
            row("b.pdf", "amoxicilline + acide clavulanique", source_version="version 01"),
            row("c.pdf", "paracétamol", source="dzair-pharma"),
            row("d.pdf", "amoxicilline"),
            row("e.pdf", "losartan + hydrochlorothiazide"),
        ],
    )
    return tmp_path, manifest


def test_returns_bytes_and_provenance_of_the_drug(saved):
    base, manifest = saved
    results = pharmnet.collect("paracétamol", manifest, base)
    assert len(results) == 1
    raw, record = results[0]
    assert raw == b"fictional bytes A"
    assert record.drug_name == "paracétamol"
    assert record.source_name == "pharmnet"
    assert record.source_url == "https://example.org/fictional-page"
    assert record.collected_at == datetime(2026, 11, 17)
    assert record.language == "fr"
    assert record.authority_level == 4
    assert record.format == "pdf-text"
    assert record.robots_status == "manual"
    assert record.doc_id == ""
    assert record.license_notes.startswith("doc_type=leaflet")


def test_record_is_identical_to_the_one_of_the_manual_ingest_cli(saved):
    base, manifest = saved
    _, record = pharmnet.collect("amoxicilline + acide clavulanique", manifest, base)[0]
    assert record == build_record(
        row("b.pdf", "amoxicilline + acide clavulanique", source_version="version 01")
    )
    assert record.source_version == "version 01"


def test_drug_name_ignores_accents_and_case(saved):
    base, manifest = saved
    assert len(pharmnet.collect("PARACETAMOL", manifest, base)) == 1
    assert len(pharmnet.collect("  Paracétamol ", manifest, base)) == 1


def test_a_drug_does_not_return_the_combination_that_contains_it(saved):
    base, manifest = saved
    single = pharmnet.collect("amoxicilline", manifest, base)
    assert [raw for raw, _ in single] == [b"fictional bytes D"]
    assert all(rec.drug_name == "amoxicilline" for _, rec in single)
    combo = pharmnet.collect("amoxicilline + acide clavulanique", manifest, base)
    assert [raw for raw, _ in combo] == [b"fictional bytes B"]
    assert pharmnet.collect("losartan", manifest, base) == []
    assert pharmnet.collect("hydrochlorothiazide", manifest, base) == []
    both = pharmnet.collect("losartan + hydrochlorothiazide", manifest, base)
    assert [raw for raw, _ in both] == [b"fictional bytes E"]


def test_a_combination_alone_is_not_returned_for_its_first_drug(tmp_path):
    (tmp_path / "a.pdf").write_bytes(b"x")
    manifest = tmp_path / "manifest.csv"
    write_manifest(manifest, [row("a.pdf", "amoxicilline + acide clavulanique")])
    assert pharmnet.collect("amoxicilline", manifest, tmp_path) == []


def test_other_sources_and_unknown_drugs_give_nothing(saved):
    base, manifest = saved
    assert pharmnet.collect("ibuprofène", manifest, base) == []
    ignored = [rec for _, rec in pharmnet.collect("paracétamol", manifest, base)]
    assert all(rec.source_name == "pharmnet" for rec in ignored)


def test_missing_manifest_or_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        pharmnet.collect("paracétamol", tmp_path / "nope.csv", tmp_path)
    manifest = tmp_path / "manifest.csv"
    write_manifest(manifest, [row("gone.pdf", "paracétamol")])
    with pytest.raises(FileNotFoundError):
        pharmnet.collect("paracétamol", manifest, tmp_path)


def test_invalid_row_is_reported_by_the_shared_builder(tmp_path):
    (tmp_path / "a.pdf").write_bytes(b"x")
    manifest = tmp_path / "manifest.csv"
    write_manifest(manifest, [row("a.pdf", "paracétamol", doc_type="brochure")])
    with pytest.raises(ValueError):
        pharmnet.collect("paracétamol", manifest, tmp_path)
