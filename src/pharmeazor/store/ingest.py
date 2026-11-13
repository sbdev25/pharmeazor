"""Ingest one raw document: save, convert, clean, hash, deduplicate, store.

Collectors never write to the database. They hand (raw_bytes, DocumentRecord)
to ingest_document(), which is the only place that touches data/ and the DB.
"""

from __future__ import annotations

import hashlib
import logging
import shutil
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from bs4 import BeautifulSoup

from pharmeazor.convert.clean import clean_text
from pharmeazor.convert.ocr import ocr_pdf
from pharmeazor.convert.pdf import ScannedPdfError, convert_pdf
from pharmeazor.store.db import hash_exists, insert_document, make_doc_id
from pharmeazor.store.models import DocumentRecord

logger = logging.getLogger(__name__)

OCR_LANGS = ("fra", "ara")
_EXT_BY_FORMAT = {
    "html": "html",
    "pdf-text": "pdf",
    "pdf-scan": "pdf",
    "table": "csv",
}


@dataclass(frozen=True)
class IngestResult:
    status: Literal["new", "duplicate", "failed"]
    doc_id: str | None = None
    reason: str = ""


def html_to_text(raw: bytes) -> str:
    """Minimal HTML to text. Wording is kept; only markup is removed."""
    soup = BeautifulSoup(raw, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return soup.get_text(separator="\n")


def _sha256(data: bytes | str) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _fail(raw_path: Path, created: bool, data_dir: Path, reason: str) -> IngestResult:
    """Keep the raw file in data/raw/_failed/ for inspection; nothing is inserted."""
    if created and raw_path.exists():
        failed_dir = data_dir / "raw" / "_failed"
        failed_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(raw_path), str(failed_dir / raw_path.name))
    logger.warning("ingest failed: %s", reason)
    return IngestResult(status="failed", reason=reason)


def ingest_document(
    conn: sqlite3.Connection,
    raw_bytes: bytes,
    record: DocumentRecord,
    data_dir: str | Path = "data",
) -> IngestResult:
    data_dir = Path(data_dir)
    ext = _EXT_BY_FORMAT.get(record.format)
    if ext is None:
        return IngestResult(status="failed", reason=f"unsupported format: {record.format}")

    raw_dir = data_dir / "raw"
    text_dir = data_dir / "text"
    raw_dir.mkdir(parents=True, exist_ok=True)
    text_dir.mkdir(parents=True, exist_ok=True)

    raw_path = raw_dir / f"{_sha256(raw_bytes)[:16]}.{ext}"
    created = not raw_path.exists()
    if created:
        raw_path.write_bytes(raw_bytes)

    # 1. Convert to text
    stored_record = record
    try:
        if ext == "html":
            text = html_to_text(raw_bytes)
        elif ext == "pdf":
            try:
                text = convert_pdf(raw_path)
            except ScannedPdfError:
                text = ocr_pdf(raw_path, OCR_LANGS)
                stored_record = record.model_copy(update={"format": "pdf-scan"})
        else:
            text = raw_bytes.decode("utf-8")
    except Exception as exc:  # noqa: BLE001 - any conversion error is a failed ingest
        logger.exception("conversion failed")
        return _fail(raw_path, created, data_dir, f"conversion error: {exc}")

    # 2. Clean (M4's cleaner; never changes numbers or wording)
    text = clean_text(text)
    if not text.strip():
        return _fail(raw_path, created, data_dir, "empty text after conversion")

    # 3. Deduplicate on the cleaned text
    content_hash = _sha256(text)
    if hash_exists(conn, content_hash):
        if created:
            raw_path.unlink()
        return IngestResult(status="duplicate", doc_id=make_doc_id(content_hash))

    # 4. Save text, then insert
    doc_id = make_doc_id(content_hash)
    text_path = text_dir / f"{doc_id}.txt"
    with open(text_path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)

    stored_record = stored_record.model_copy(update={"doc_id": doc_id})
    inserted = insert_document(conn, stored_record, content_hash, str(raw_path), str(text_path))
    if inserted is None:  # lost a race with another insert
        return IngestResult(status="duplicate", doc_id=doc_id)
    return IngestResult(status="new", doc_id=inserted)
