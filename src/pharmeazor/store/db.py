# src/pharmeazor/store/db.py
"""SQLite persistence for document provenance records.

The UNIQUE constraint on ``content_hash`` (SHA-256 of the cleaned text) is what
makes collection replayable: inserting the same content twice is a no-op.
"""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from pharmeazor.store.models import DocumentRecord

logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id          TEXT PRIMARY KEY,
    drug_name       TEXT NOT NULL,
    source_name     TEXT NOT NULL,
    source_url      TEXT NOT NULL,
    collected_at    TEXT NOT NULL,
    language        TEXT NOT NULL,
    authority_level INTEGER NOT NULL,
    format          TEXT NOT NULL,
    robots_status   TEXT NOT NULL,
    license_notes   TEXT NOT NULL DEFAULT '',
    content_hash    TEXT NOT NULL UNIQUE,
    raw_path        TEXT,
    text_path       TEXT
);
CREATE INDEX IF NOT EXISTS idx_documents_drug ON documents (drug_name);
CREATE INDEX IF NOT EXISTS idx_documents_source ON documents (source_name);
"""

_COLUMNS = (
    "doc_id, drug_name, source_name, source_url, collected_at, language, "
    "authority_level, format, robots_status, license_notes, content_hash, "
    "raw_path, text_path"
)


def make_doc_id(content_hash: str) -> str:
    """Deterministic document id derived from the content hash."""
    return f"doc_{content_hash[:12]}"


@contextmanager
def connect(db_path: Path | str) -> Iterator[sqlite3.Connection]:
    """Open a connection, make sure the schema exists, commit/close on exit."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(SCHEMA)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def hash_exists(conn: sqlite3.Connection, content_hash: str) -> bool:
    row = conn.execute("SELECT 1 FROM documents WHERE content_hash = ?", (content_hash,)).fetchone()
    return row is not None


def insert_document(
    conn: sqlite3.Connection,
    record: DocumentRecord,
    content_hash: str,
    raw_path: str | None = None,
    text_path: str | None = None,
) -> str | None:
    """Insert a document. Return its doc_id, or None if the content is a duplicate."""
    doc_id = record.doc_id or make_doc_id(content_hash)
    try:
        conn.execute(
            f"INSERT INTO documents ({_COLUMNS}) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                doc_id,
                record.drug_name,
                record.source_name,
                record.source_url,
                record.collected_at.isoformat(),
                record.language,
                record.authority_level,
                record.format,
                record.robots_status,
                record.license_notes,
                content_hash,
                raw_path,
                text_path,
            ),
        )
    except sqlite3.IntegrityError:
        logger.info("Duplicate content skipped (hash %s...)", content_hash[:12])
        return None
    return doc_id


def get_document(conn: sqlite3.Connection, doc_id: str) -> DocumentRecord | None:
    row = conn.execute(f"SELECT {_COLUMNS} FROM documents WHERE doc_id = ?", (doc_id,)).fetchone()
    return _row_to_record(row) if row else None


def count_documents(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]


def list_documents(
    conn: sqlite3.Connection,
    drug_name: str | None = None,
    source_name: str | None = None,
) -> list[DocumentRecord]:
    query = f"SELECT {_COLUMNS} FROM documents"
    clauses: list[str] = []
    params: list[str] = []
    if drug_name is not None:
        clauses.append("drug_name = ?")
        params.append(drug_name)
    if source_name is not None:
        clauses.append("source_name = ?")
        params.append(source_name)
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY collected_at, doc_id"
    return [_row_to_record(r) for r in conn.execute(query, params).fetchall()]


def _row_to_record(row: sqlite3.Row) -> DocumentRecord:
    return DocumentRecord(
        doc_id=row["doc_id"],
        drug_name=row["drug_name"],
        source_name=row["source_name"],
        source_url=row["source_url"],
        collected_at=datetime.fromisoformat(row["collected_at"]),
        language=row["language"],
        authority_level=row["authority_level"],
        format=row["format"],
        robots_status=row["robots_status"],
        license_notes=row["license_notes"],
    )
