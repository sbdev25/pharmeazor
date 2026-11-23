"""Cut ingested text into short passages that can be cited.

A passage points to its document by doc_id; source details stay on
DocumentRecord. Text is copied from the source, never rewritten.
"""

from __future__ import annotations

import csv
import io
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

PassageKind = Literal["section", "nomenclature_row", "interaction_row"]

MINISTRY_FIELDS: tuple[str, ...] = (
    "dci",
    "brand",
    "form",
    "dosage",
    "packaging",
    "registration_number",
    "code",
    "holder",
    "holder_country",
    "type",
    "status",
    "registration_date_initial",
    "registration_date_final",
)


class Passage(BaseModel):
    """One short, citable piece of an ingested document."""

    model_config = ConfigDict(extra="forbid")

    passage_id: str
    doc_id: str
    kind: PassageKind
    section: str | None = None
    page: int | None = Field(default=None, ge=1)  # 1-based, as in [[PAGE n]]
    locator: str  # where to find it in the source (row, page, version)
    text: str


def passage_id(doc_id: str, index: int) -> str:
    return f"{doc_id}-{index:05d}"


def _csv_rows(text: str) -> list[dict[str, str]]:
    # newline="" keeps newlines that sit inside quoted fields.
    return list(csv.DictReader(io.StringIO(text, newline="")))


def ministry_passages(text: str, doc_id: str) -> list[Passage]:
    """One passage per nomenclature row (extract files have no page markers)."""
    passages: list[Passage] = []
    for index, row in enumerate(_csv_rows(text), start=1):
        lines = [
            f"{field}: {row[field]}" for field in MINISTRY_FIELDS if (row.get(field) or "").strip()
        ]
        if not lines:
            continue
        passages.append(
            Passage(
                passage_id=passage_id(doc_id, index),
                doc_id=doc_id,
                kind="nomenclature_row",
                locator=f"csv_row={index}; row_number={row.get('row_number', '')}",
                text="\n".join(lines),
            )
        )
    return passages


def ansm_passages(text: str, doc_id: str) -> list[Passage]:
    """One passage per interaction row. The description is kept as written."""
    passages: list[Passage] = []
    for index, row in enumerate(_csv_rows(text), start=1):
        lines = [f"drug_a: {row.get('drug_a') or ''}"]
        if (row.get("drug_a_note") or "").strip():
            lines.append(f"drug_a_note: {row['drug_a_note']}")
        lines.append(f"drug_b: {row.get('drug_b') or ''}")
        if (row.get("level_raw") or "").strip():
            lines.append(f"level: {row['level_raw']}")
        lines.append(f"description: {row.get('description') or ''}")
        locator = (
            f"csv_row={index}; source_page={row.get('source_page', '')} (0-based); "
            f"version={row.get('version', '')}"
        )
        passages.append(
            Passage(
                passage_id=passage_id(doc_id, index),
                doc_id=doc_id,
                kind="interaction_row",
                locator=locator,
                text="\n".join(lines),
            )
        )
    return passages
