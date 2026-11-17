# tests/test_models.py
from datetime import datetime

import pytest
from pydantic import ValidationError

from pharmeazor.store.models import DocumentRecord


def make(**overrides) -> DocumentRecord:
    data = dict(
        drug_name="testdrug",
        source_name="dzair-pharma",
        source_url="https://example.org/page",
        collected_at=datetime(2026, 11, 9, 10, 0, 0),
        language="fr",
        authority_level=4,
        format="html",
        robots_status="allowed",
    )
    data.update(overrides)
    return DocumentRecord(**data)


def test_valid_record_has_defaults():
    rec = make()
    assert rec.doc_id == ""
    assert rec.license_notes == ""


def test_json_roundtrip():
    rec = make(license_notes="ToS read 2026-11-09")
    assert DocumentRecord.model_validate_json(rec.model_dump_json()) == rec


@pytest.mark.parametrize(
    "field,value",
    [
        ("authority_level", 5),
        ("authority_level", 0),
        ("format", "pdf_text"),
        ("language", "de"),
        ("robots_status", "yes"),
        ("drug_name", ""),
    ],
)
def test_invalid_values_rejected(field, value):
    with pytest.raises(ValidationError):
        make(**{field: value})


def test_unknown_field_rejected():
    with pytest.raises(ValidationError):
        make(sourcename="typo")


def test_missing_required_field_rejected():
    with pytest.raises(ValidationError):
        DocumentRecord(drug_name="x")


def test_source_version_defaults_to_none():
    assert make().source_version is None


def test_source_version_accepts_a_string():
    rec = make(source_version="ANSM Thésaurus, version 15 Sept 2023")
    assert rec.source_version == "ANSM Thésaurus, version 15 Sept 2023"


def test_source_version_json_roundtrip():
    rec = make(source_version="v1")
    assert DocumentRecord.model_validate_json(rec.model_dump_json()) == rec


def test_source_version_typo_still_rejected():
    with pytest.raises(ValidationError):
        make(source_versoin="typo")
