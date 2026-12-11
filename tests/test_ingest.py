from datetime import datetime

import pytest

from pharmeazor.store import ingest
from pharmeazor.store.db import connect, count_documents, get_document
from pharmeazor.store.ingest import ingest_document
from pharmeazor.store.models import DocumentRecord


def make_record(fmt: str = "html") -> DocumentRecord:
    return DocumentRecord(
        doc_id="pending",
        drug_name="testdrug",
        source_name="test",
        source_url="file://sample",
        collected_at=datetime(2026, 11, 13),
        language="fr",
        authority_level=4,
        format=fmt,
        robots_status="manual",
        license_notes="",
    )


HTML = b"<html><body><p>Dose 1,5 g et 500 mg</p><script>x=1</script></body></html>"


@pytest.fixture
def env(tmp_path):
    with connect(tmp_path / "t.db") as conn:
        yield conn, tmp_path / "data"


def test_new_html_is_stored(env):
    conn, data = env
    res = ingest_document(conn, HTML, make_record(), data)
    assert res.status == "new"
    assert count_documents(conn) == 1
    text = (data / "text" / f"{res.doc_id}.txt").read_text(encoding="utf-8")
    assert "Dose 1,5 g et 500 mg" in text
    assert "x=1" not in text


def test_same_bytes_twice_is_duplicate(env):
    conn, data = env
    ingest_document(conn, HTML, make_record(), data)
    res = ingest_document(conn, HTML, make_record(), data)
    assert res.status == "duplicate"
    assert count_documents(conn) == 1
    assert len(list((data / "raw").glob("*.html"))) == 1


def test_same_text_other_bytes_is_duplicate_and_extra_raw_removed(env):
    conn, data = env
    ingest_document(conn, HTML, make_record(), data)
    other = b'<html><body><p class="x">Dose 1,5 g et 500 mg</p></body></html>'
    res = ingest_document(conn, other, make_record(), data)
    assert res.status == "duplicate"
    assert count_documents(conn) == 1
    assert len(list((data / "raw").glob("*.html"))) == 1


def test_empty_html_fails_and_keeps_raw(env):
    conn, data = env
    res = ingest_document(conn, b"<html><body></body></html>", make_record(), data)
    assert res.status == "failed"
    assert count_documents(conn) == 0
    assert len(list((data / "raw" / "_failed").iterdir())) == 1


def test_unsupported_format_fails(env):
    conn, data = env
    bad = make_record().model_copy(update={"format": "docx"})
    res = ingest_document(conn, b"x", bad, data)
    assert res.status == "failed"
    assert count_documents(conn) == 0


def test_conversion_error_fails(env, monkeypatch):
    conn, data = env

    def boom(path):
        raise RuntimeError("bad pdf")

    monkeypatch.setattr(ingest, "convert_pdf", boom)
    res = ingest_document(conn, b"%PDF-fake", make_record("pdf-text"), data)
    assert res.status == "failed"
    assert count_documents(conn) == 0
    assert len(list((data / "raw" / "_failed").iterdir())) == 1


def test_scanned_pdf_falls_back_to_ocr(env, monkeypatch):
    conn, data = env
    calls = {}

    def scanned(path):
        raise ingest.ScannedPdfError(path, [1], 1)

    def fake_ocr(path, langs):
        calls["langs"] = tuple(langs)
        return "[[PAGE 1]]\nPosologie 500 mg"

    monkeypatch.setattr(ingest, "convert_pdf", scanned)
    monkeypatch.setattr(ingest, "ocr_pdf", fake_ocr)
    res = ingest_document(conn, b"%PDF-fake-scan", make_record("pdf-text"), data)
    assert res.status == "new"
    assert calls["langs"] == ("fra", "ara")
    stored = get_document(conn, res.doc_id)
    assert stored is not None
    assert stored.format == "pdf-scan"


def test_real_text_pdf(env):
    pymupdf = pytest.importorskip("pymupdf")
    doc = pymupdf.open()
    page = doc.new_page()
    body = "Posologie: la dose est de 500 mg par jour. " * 12
    page.insert_textbox(pymupdf.Rect(50, 50, 550, 750), body)
    conn, data = env
    res = ingest_document(conn, doc.tobytes(), make_record("pdf-text"), data)
    assert res.status == "new"
    text = (data / "text" / f"{res.doc_id}.txt").read_text(encoding="utf-8")
    assert "500 mg" in text
    assert "[[PAGE 1]]" in text
