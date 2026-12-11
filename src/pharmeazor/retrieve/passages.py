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


MAX_PASSAGE_CHARS = 1200


def _split_text(text: str, limit: int = MAX_PASSAGE_CHARS) -> list[str]:
    """Split on blank lines, then pack paragraphs up to `limit` characters.

    A single paragraph longer than `limit` is split at line boundaries.
    Characters are never changed.
    """
    blocks: list[str] = []
    for paragraph in text.split("\n\n"):
        if not paragraph.strip():
            continue
        if len(paragraph) <= limit:
            blocks.append(paragraph.strip())
            continue
        current: list[str] = []
        size = 0
        for line in paragraph.split("\n"):
            if current and size + len(line) + 1 > limit:
                blocks.append("\n".join(current).strip())
                current, size = [], 0
            current.append(line)
            size += len(line) + 1
        if "".join(current).strip():
            blocks.append("\n".join(current).strip())
    packed: list[str] = []
    for block in blocks:
        if packed and len(packed[-1]) + len(block) + 2 <= limit:
            packed[-1] = packed[-1] + "\n\n" + block
        else:
            packed.append(block)
    return packed


def anpp_passages(text: str, doc_id: str) -> tuple[list[Passage], list[str]]:
    """Passages from the sections found by find_sections.

    Returns (passages, not_found_section_names). Missing or ambiguous
    sections give no passage; nothing is guessed.
    """
    from pharmeazor.extract.finder import find_sections

    result = find_sections(text, doc_id=doc_id)
    passages: list[Passage] = []
    index = 0
    for section in result.sections:
        for piece in section.pieces:
            for chunk in _split_text(piece.text):
                index += 1
                passages.append(
                    Passage(
                        passage_id=passage_id(doc_id, index),
                        doc_id=doc_id,
                        kind="section",
                        section=section.name,
                        page=piece.page,
                        locator=f"page={piece.page}; heading={section.matched_heading}",
                        text=chunk,
                    )
                )
    return passages, list(result.not_found)


def pharmnet_passages(text: str, doc_id: str) -> list[Passage]:
    # Pharm'Net leaflets (level 4): cut per page, no section detection.
    # Text is copied from the page, characters are never changed.
    from pharmeazor.convert.pdf import split_pages

    passages: list[Passage] = []
    index = 0
    for page_no, page_text in sorted(split_pages(text).items()):
        for chunk in _split_text(page_text):
            index += 1
            passages.append(
                Passage(
                    passage_id=passage_id(doc_id, index),
                    doc_id=doc_id,
                    kind="section",
                    section=None,
                    page=page_no if page_no >= 1 else None,
                    locator=f"page={page_no}; no section detection (pharmnet)",
                    text=chunk,
                )
            )
    return passages


def dailymed_passages(text: str, doc_id: str) -> list[Passage]:
    # DailyMed labels (level 3, English): cut per page, no section detection.
    # find_sections has French headings, so it is not used here.
    # Text is copied from the page, characters are never changed.
    from pharmeazor.convert.pdf import split_pages

    passages: list[Passage] = []
    index = 0
    for page_no, page_text in sorted(split_pages(text).items()):
        for chunk in _split_text(page_text):
            index += 1
            passages.append(
                Passage(
                    passage_id=passage_id(doc_id, index),
                    doc_id=doc_id,
                    kind="section",
                    section=None,
                    page=page_no if page_no >= 1 else None,
                    locator=f"page={page_no}; no section detection (dailymed)",
                    text=chunk,
                )
            )
    return passages
