import pytest

from pharmeazor.ingest_manual import DOC_TYPES, build_record


def _row(doc_type: str) -> dict[str, str]:
    return {
        "file_path": "x.csv",
        "drug": "clarithromycine",
        "source": "ministry",
        "source_url": "https://example.org/file.xlsx",
        "collected_at": "2026-11-18",
        "language": "fr",
        "authority_level": "2",
        "format": "table",
        "source_version": "test version",
        "doc_type": doc_type,
        "notes": "",
    }


def test_table_is_an_allowed_doc_type() -> None:
    assert "table" in DOC_TYPES


def test_table_row_builds_a_level_2_record() -> None:
    record = build_record(_row("table"))
    assert record.authority_level == 2
    assert record.format == "table"
    assert record.license_notes == "doc_type=table"


def test_unknown_doc_type_is_still_rejected() -> None:
    with pytest.raises(ValueError):
        build_record(_row("label"))
