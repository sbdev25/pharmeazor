# tests/test_db.py
from datetime import datetime

import pytest

from pharmeazor.store import db
from pharmeazor.store.models import DocumentRecord


def make_record(**overrides) -> DocumentRecord:
    data = dict(
        drug_name="paracetamol",
        source_name="dzair-pharma",
        source_url="https://example.org/paracetamol",
        collected_at=datetime(2026, 11, 9, 12, 0, 0),
        language="fr",
        authority_level=4,
        format="html",
        robots_status="allowed",
    )
    data.update(overrides)
    return DocumentRecord(**data)


@pytest.fixture
def conn(tmp_path):
    with db.connect(tmp_path / "test.sqlite") as c:
        yield c


def test_schema_created_and_empty(conn):
    assert db.count_documents(conn) == 0


def test_insert_returns_deterministic_doc_id(conn):
    doc_id = db.insert_document(conn, make_record(), "a" * 64)
    assert doc_id == "doc_" + "a" * 12
    assert db.count_documents(conn) == 1


def test_insert_keeps_existing_doc_id(conn):
    doc_id = db.insert_document(conn, make_record(doc_id="custom-1"), "b" * 64)
    assert doc_id == "custom-1"


def test_duplicate_hash_is_skipped(conn):
    first = db.insert_document(conn, make_record(), "c" * 64)
    second = db.insert_document(
        conn, make_record(source_name="medalgerie", source_url="https://other.org"), "c" * 64
    )
    assert first is not None
    assert second is None
    assert db.count_documents(conn) == 1


def test_different_hash_is_inserted(conn):
    db.insert_document(conn, make_record(), "d" * 64)
    db.insert_document(conn, make_record(), "e" * 64)
    assert db.count_documents(conn) == 2


def test_hash_exists(conn):
    assert not db.hash_exists(conn, "f" * 64)
    db.insert_document(conn, make_record(), "f" * 64)
    assert db.hash_exists(conn, "f" * 64)


def test_roundtrip_preserves_all_fields(conn):
    original = make_record(license_notes="public leaflet", format="pdf-scan", language="ar")
    doc_id = db.insert_document(conn, original, "1" * 64, "raw/x.pdf", "text/x.txt")
    loaded = db.get_document(conn, doc_id)
    assert loaded is not None
    assert loaded.model_dump() == original.model_copy(update={"doc_id": doc_id}).model_dump()


def test_get_missing_document_returns_none(conn):
    assert db.get_document(conn, "doc_missing") is None


def test_list_filters(conn):
    db.insert_document(conn, make_record(drug_name="ibuprofen"), "2" * 64)
    db.insert_document(conn, make_record(drug_name="paracetamol"), "3" * 64)
    db.insert_document(
        conn, make_record(drug_name="paracetamol", source_name="anpp", authority_level=1), "4" * 64
    )
    assert len(db.list_documents(conn)) == 3
    assert len(db.list_documents(conn, drug_name="paracetamol")) == 2
    assert len(db.list_documents(conn, source_name="anpp")) == 1
    assert len(db.list_documents(conn, drug_name="paracetamol", source_name="anpp")) == 1


def test_persistence_across_connections(tmp_path):
    path = tmp_path / "persist.sqlite"
    with db.connect(path) as c:
        db.insert_document(c, make_record(), "5" * 64)
    with db.connect(path) as c:
        assert db.count_documents(c) == 1
        assert db.hash_exists(c, "5" * 64)
