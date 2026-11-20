# src/pharmeazor/convert/ansm.py
"""Parse the ANSM Thesaurus des interactions medicamenteuses (PDF text layer).

Source: manually downloaded PDF (authority level 3, foreign, complement only).
The PDF itself is never committed. Original wording is preserved: the only
change made to text is stripping trailing spaces at line ends; lines of one
description are joined with a newline. Nothing is corrected or completed.

Every row carries the source URL and the download date (required, no
default), because the ANSM legal notice asks for source and date to be shown.

Layout handled (observed in the real PDF, PyMuPDF text, not tables):

    <printed page number>            (first line of a page, dropped)
    DRUG A                           (heading, font size 10)
    free text / "Voir aussi" / (...) (optional, all kept in drug_a_note)
    + DRUG B                         (block start; may wrap onto a 2nd line)
    <level line>                     (one of 4 spellings, or a composite code)
    description lines ...

Headings are detected from font size when reading a PDF (parse_ansm_pdf).
The text-only entry point (parse_ansm_pages) uses an all-capitals rule and
exists for tests and for pages without font information.

Front matter: the real PDF has an introduction page whose body text is also
size 10. Every page before the first page containing a '+ ' line is front
matter: its lines are never headings and are listed in ``orphan_lines``.

Blocks with a composite code (e.g. "ASDEC - PE") keep the raw code in
``level_raw`` and leave ``level`` empty. Blocks without any level line are
reported, never given a level. Nothing is merged or deduplicated.
"""

import csv
import io
import logging
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

import pymupdf

logger = logging.getLogger(__name__)

PARSER_VERSION = "4"
# Same string as the manifest column source_version (agreed with M1).
DEFAULT_VERSION = "15 Sept 2023"

# Heading style observed in the real PDF: every drug A heading is size 10.
HEADING_SIZE = 10.0
HEADING_TOLERANCE = 0.5

# Exact spellings found in the real text -> normalized label (our own label).
LEVEL_LABELS: dict[str, str] = {
    "CONTRE-INDICATION": "contre-indication",
    "Association DECONSEILLEE": "association déconseillée",
    "Précaution d'emploi": "précaution d'emploi",
    "A prendre en compte": "à prendre en compte",
}
_COMPOSITE_RE = re.compile(r"(?:CI|ASDEC|PE|APEC)(?: - (?:CI|ASDEC|PE|APEC))+")

CSV_COLUMNS = (
    "drug_a",
    "drug_a_note",
    "drug_b",
    "level_raw",
    "level",
    "description",
    "source_page",
    "version",
    "version_note",
    "source_url",
    "downloaded_at",
)

# Descriptions normally end with one of these. Others are reported, not changed.
_TERMINAL_CHARS = '.)»…?!:;"'

# One line of a page: (text, is_heading).
TaggedLine = tuple[str, bool]


class AnsmError(Exception):
    """Raised when the ANSM PDF cannot be read."""


class BlockRef(NamedTuple):
    """Short reference to a block, used in the report."""

    page: int
    drug_a: str
    drug_b: str
    level_raw: str


class _Line(NamedTuple):
    page: int
    text: str
    heading: bool


@dataclass(frozen=True)
class AnsmRow:
    """One interaction block, text exactly as in the source."""

    drug_a: str
    drug_a_note: str
    drug_b: str
    level_raw: str
    level: str
    description: str
    source_page: int
    version: str
    version_note: str
    source_url: str
    downloaded_at: str


@dataclass
class ParseReport:
    """What was parsed and what needs a human look. Nothing is silently dropped."""

    n_pages: int = 0
    n_rows: int = 0
    n_headings: int = 0
    n_level_simple: int = 0
    n_level_composite: int = 0
    n_level_missing: int = 0
    blank_lines_skipped: int = 0
    heading_source: str = "text"
    front_matter_pages: list[int] = field(default_factory=list)
    composite_blocks: list[BlockRef] = field(default_factory=list)
    missing_level_blocks: list[BlockRef] = field(default_factory=list)
    empty_description_blocks: list[BlockRef] = field(default_factory=list)
    unfinished_description_blocks: list[BlockRef] = field(default_factory=list)
    no_heading_blocks: list[BlockRef] = field(default_factory=list)
    orphan_lines: list[tuple[int, str]] = field(default_factory=list)
    suspect_caps_lines: list[tuple[int, str]] = field(default_factory=list)
    unexpected_first_lines: list[tuple[int, str]] = field(default_factory=list)
    adjacent_heading_lines: list[tuple[int, str]] = field(default_factory=list)
    heading_not_caps: list[tuple[int, str]] = field(default_factory=list)
    plain_text_mismatch_pages: list[int] = field(default_factory=list)

    def summary_lines(self, sample: int = 5) -> list[str]:
        """Human-readable summary (ascii-escaped samples, safe for any console)."""
        out = [
            f"pages: {self.n_pages}",
            f"heading source: {self.heading_source}",
            f"front matter pages: {self.front_matter_pages}",
            f"rows: {self.n_rows}",
            f"headings (drug A): {self.n_headings}",
            f"level simple: {self.n_level_simple}",
            f"level composite: {self.n_level_composite}",
            f"level missing: {self.n_level_missing}",
            f"blank lines skipped: {self.blank_lines_skipped}",
            f"orphan lines: {len(self.orphan_lines)}",
            f"suspect all-caps lines: {len(self.suspect_caps_lines)}",
            f"empty descriptions: {len(self.empty_description_blocks)}",
            f"descriptions without final punctuation: "
            f"{len(self.unfinished_description_blocks)}",
            f"blocks without heading: {len(self.no_heading_blocks)}",
            f"unexpected first lines: {len(self.unexpected_first_lines)}",
            f"adjacent heading lines: {len(self.adjacent_heading_lines)}",
            f"headings not all caps: {len(self.heading_not_caps)}",
            f"pages where font text != plain text: " f"{len(self.plain_text_mismatch_pages)}",
        ]
        samples: list[tuple[str, Sequence[object]]] = [
            ("missing level", self.missing_level_blocks),
            ("empty description", self.empty_description_blocks),
            ("unfinished description", self.unfinished_description_blocks),
            ("no heading", self.no_heading_blocks),
            ("suspect caps", self.suspect_caps_lines),
            ("orphan", self.orphan_lines),
            ("unexpected first line", self.unexpected_first_lines),
            ("adjacent heading", self.adjacent_heading_lines),
            ("heading not caps", self.heading_not_caps),
            ("text mismatch page", self.plain_text_mismatch_pages),
        ]
        for label, items in samples:
            for item in items[:sample]:
                out.append(f"  {label}: {ascii(item)}")
        return out


@dataclass
class _Block:
    page: int
    drug_a: str
    drug_a_note: str
    drug_b: str
    level_raw: str
    level: str
    description_lines: list[str] = field(default_factory=list)


def _is_level_line(text: str) -> bool:
    stripped = text.strip()
    return stripped in LEVEL_LABELS or bool(_COMPOSITE_RE.fullmatch(stripped))


def _is_caps_heading(text: str) -> bool:
    """True for an all-capitals line that could be a drug A heading."""
    stripped = text.strip()
    if not stripped or stripped.startswith(("+", "(")):
        return False
    if not any(char.isalpha() for char in stripped):
        return False
    if stripped != stripped.upper():
        return False
    return not _is_level_line(stripped)


def _scan_heading(lines: list[_Line], index: int) -> tuple[str, str, int] | None:
    """Text-only rule: return (name, note, index of the next '+ ' line).

    A heading is one all-capitals line, then optional "Voir aussi" or
    parenthesised lines, then a '+ ' line.
    """
    text = lines[index].text
    if not _is_caps_heading(text):
        return None
    notes: list[str] = []
    position = index + 1
    while position < len(lines):
        candidate = lines[position].text
        if candidate.startswith("+ "):
            return text.rstrip(), "\n".join(notes), position
        if candidate.startswith(("Voir aussi", "(")):
            notes.append(candidate.rstrip())
            position += 1
            continue
        return None
    return None


def _tag_plain_text(text: str) -> list[TaggedLine]:
    """Plain page text -> lines with no heading information."""
    return [(line, False) for line in text.split("\n")]


def _front_matter_pages(pages: Sequence[Sequence[TaggedLine]]) -> list[int]:
    """Indexes of the pages before the first page that has a '+ ' line."""
    for page_index, page_lines in enumerate(pages):
        if any(text.startswith("+ ") for text, _ in page_lines):
            return list(range(page_index))
    return list(range(len(pages)))


def _flatten(pages: Sequence[Sequence[TaggedLine]], report: ParseReport) -> list[_Line]:
    """Flatten pages into lines, dropping page numbers and blank lines."""
    out: list[_Line] = []
    for page_index, page_lines in enumerate(pages):
        lines = list(page_lines)
        if lines and lines[0][0].strip() == str(page_index):
            lines = lines[1:]
        else:
            report.unexpected_first_lines.append((page_index, lines[0][0] if lines else ""))
        for text, heading in lines:
            if not text.strip():
                report.blank_lines_skipped += 1
                continue
            out.append(_Line(page_index, text, heading))
    return out


@dataclass(frozen=True)
class _Provenance:
    version: str
    version_note: str
    source_url: str
    downloaded_at: str


class _Parser:
    def __init__(
        self,
        lines: list[_Line],
        report: ParseReport,
        provenance: _Provenance,
        font_mode: bool,
    ) -> None:
        self._lines = lines
        self._report = report
        self._prov = provenance
        self._font_mode = font_mode
        self._rows: list[AnsmRow] = []
        self._drug_a = ""
        self._drug_a_note = ""
        self._block: _Block | None = None

    def run(self) -> list[AnsmRow]:
        index = 0
        while index < len(self._lines):
            line = self._lines[index]
            if self._font_mode and line.heading:
                index = self._start_font_heading(index)
                continue
            if not self._font_mode:
                heading = _scan_heading(self._lines, index)
                if heading is not None:
                    self._flush()
                    self._drug_a, self._drug_a_note, index = heading
                    self._report.n_headings += 1
                    continue
            if line.text.startswith("+ "):
                self._flush()
                index = self._start_block(index)
                continue
            if self._block is not None:
                if _is_caps_heading(line.text):
                    self._report.suspect_caps_lines.append((line.page, line.text))
                self._block.description_lines.append(line.text.rstrip())
            else:
                self._report.orphan_lines.append((line.page, line.text))
            index += 1
        self._flush()
        return self._rows

    def _start_font_heading(self, index: int) -> int:
        """Heading from font size; all lines up to the next '+ ' are its note."""
        self._flush()
        first = self._lines[index]
        name = first.text.rstrip()
        previous = first.text
        index += 1
        while index < len(self._lines) and self._lines[index].heading:
            adjacent = self._lines[index]
            self._report.adjacent_heading_lines.append((adjacent.page, adjacent.text))
            if not previous.endswith(" "):
                break
            name = f"{name} {adjacent.text.strip()}"
            previous = adjacent.text
            index += 1
        notes: list[str] = []
        while index < len(self._lines):
            candidate = self._lines[index]
            if candidate.heading or candidate.text.startswith("+ "):
                break
            notes.append(candidate.text.rstrip())
            index += 1
        if name != name.upper():
            self._report.heading_not_caps.append((first.page, name))
        self._drug_a = name
        self._drug_a_note = "\n".join(notes)
        self._report.n_headings += 1
        return index

    def _start_block(self, index: int) -> int:
        first_line = self._lines[index]
        page = first_line.page
        drug_b = first_line.text[2:].rstrip()
        previous = first_line.text
        index += 1
        while index < len(self._lines):
            line = self._lines[index]
            if line.heading or not (previous.endswith(" ") and _is_caps_heading(line.text)):
                break
            drug_b = f"{drug_b} {line.text.strip()}"
            previous = line.text
            index += 1
        level_raw = ""
        level = ""
        if index < len(self._lines):
            candidate = self._lines[index].text.strip()
            if candidate in LEVEL_LABELS:
                level_raw = candidate
                level = LEVEL_LABELS[candidate]
                index += 1
            elif _COMPOSITE_RE.fullmatch(candidate):
                level_raw = candidate
                index += 1
        self._block = _Block(
            page=page,
            drug_a=self._drug_a,
            drug_a_note=self._drug_a_note,
            drug_b=drug_b,
            level_raw=level_raw,
            level=level,
        )
        return index

    def _flush(self) -> None:
        block = self._block
        if block is None:
            return
        self._block = None
        report = self._report
        ref = BlockRef(block.page, block.drug_a, block.drug_b, block.level_raw)
        if block.level:
            report.n_level_simple += 1
        elif block.level_raw:
            report.n_level_composite += 1
            report.composite_blocks.append(ref)
        else:
            report.n_level_missing += 1
            report.missing_level_blocks.append(ref)
        description = "\n".join(block.description_lines)
        if not description:
            report.empty_description_blocks.append(ref)
        elif description[-1] not in _TERMINAL_CHARS:
            report.unfinished_description_blocks.append(ref)
        if not block.drug_a:
            report.no_heading_blocks.append(ref)
        report.n_rows += 1
        self._rows.append(
            AnsmRow(
                drug_a=block.drug_a,
                drug_a_note=block.drug_a_note,
                drug_b=block.drug_b,
                level_raw=block.level_raw,
                level=block.level,
                description=description,
                source_page=block.page,
                version=self._prov.version,
                version_note=self._prov.version_note,
                source_url=self._prov.source_url,
                downloaded_at=self._prov.downloaded_at,
            )
        )


def _make_provenance(
    version: str, version_note: str, source_url: str, downloaded_at: str
) -> _Provenance:
    """Check the provenance values: source URL and date must never be blank."""
    for name, value in (
        ("version", version),
        ("source_url", source_url),
        ("downloaded_at", downloaded_at),
    ):
        if not value.strip():
            raise ValueError(f"{name} is required and must not be blank")
    return _Provenance(version, version_note, source_url, downloaded_at)


def _run(
    pages: Sequence[Sequence[TaggedLine]],
    report: ParseReport,
    font_mode: bool,
    provenance: _Provenance,
) -> tuple[list[AnsmRow], ParseReport]:
    lines = _flatten(pages, report)
    rows = _Parser(lines, report, provenance, font_mode).run()
    logger.info(
        "ANSM parse (%s headings): %d rows, %d composite, %d missing level, " "%d orphan lines",
        report.heading_source,
        report.n_rows,
        report.n_level_composite,
        report.n_level_missing,
        len(report.orphan_lines),
    )
    return rows, report


def parse_ansm_pages(
    pages: Sequence[str],
    version: str = DEFAULT_VERSION,
    version_note: str = "",
    *,
    source_url: str,
    downloaded_at: str,
) -> tuple[list[AnsmRow], ParseReport]:
    """Parse plain page texts (index i = page i); headings use the caps rule."""
    provenance = _make_provenance(version, version_note, source_url, downloaded_at)
    report = ParseReport(n_pages=len(pages), heading_source="text")
    tagged = [_tag_plain_text(text) for text in pages]
    return _run(tagged, report, False, provenance)


def parse_ansm_tagged_pages(
    pages: Sequence[Sequence[TaggedLine]],
    version: str = DEFAULT_VERSION,
    version_note: str = "",
    plain_text_mismatch_pages: Sequence[int] = (),
    *,
    source_url: str,
    downloaded_at: str,
) -> tuple[list[AnsmRow], ParseReport]:
    """Parse pages of (text, is_heading) lines; headings come from the tags.

    Pages before the first page with a '+ ' line are front matter: their
    heading tags are ignored and their lines are reported as orphan lines.
    """
    provenance = _make_provenance(version, version_note, source_url, downloaded_at)
    report = ParseReport(n_pages=len(pages), heading_source="font")
    report.plain_text_mismatch_pages = list(plain_text_mismatch_pages)
    front = _front_matter_pages(pages)
    report.front_matter_pages = front
    front_set = set(front)
    cleaned: list[list[TaggedLine]] = [
        [(text, False) for text, _ in page_lines] if page_index in front_set else list(page_lines)
        for page_index, page_lines in enumerate(pages)
    ]
    return _run(cleaned, report, True, provenance)


def read_pdf_pages(path: Path) -> list[str]:
    """Read the plain text of every page with PyMuPDF."""
    if not path.is_file():
        raise AnsmError(f"PDF not found: {path}")
    with pymupdf.open(str(path)) as doc:
        if doc.needs_pass:
            raise AnsmError(f"PDF is password protected: {path}")
        return [page.get_text() for page in doc]


def _is_heading_line(spans: list[dict]) -> bool:
    sized = [span for span in spans if span["text"].strip()]
    return bool(sized) and all(
        abs(span["size"] - HEADING_SIZE) <= HEADING_TOLERANCE for span in sized
    )


def _page_tagged_lines(page: pymupdf.Page) -> list[TaggedLine]:
    out: list[TaggedLine] = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            spans = line["spans"]
            text = "".join(span["text"] for span in spans)
            out.append((text, _is_heading_line(spans)))
    return out


def _non_blank(lines: Sequence[str]) -> list[str]:
    return [line for line in lines if line.strip()]


def read_pdf_tagged_pages(path: Path) -> tuple[list[list[TaggedLine]], list[int]]:
    """Read every page as (text, is_heading) lines, plus a text cross-check.

    The second value lists the pages where the non-blank line texts differ
    from PyMuPDF's plain text. It should be empty.
    """
    if not path.is_file():
        raise AnsmError(f"PDF not found: {path}")
    pages: list[list[TaggedLine]] = []
    mismatches: list[int] = []
    with pymupdf.open(str(path)) as doc:
        if doc.needs_pass:
            raise AnsmError(f"PDF is password protected: {path}")
        for page_index, page in enumerate(doc):
            tagged = _page_tagged_lines(page)
            plain = _non_blank(page.get_text().split("\n"))
            if plain != _non_blank([text for text, _ in tagged]):
                mismatches.append(page_index)
            pages.append(tagged)
    return pages, mismatches


def parse_ansm_pdf(
    path: Path,
    version: str = DEFAULT_VERSION,
    version_note: str = "",
    *,
    source_url: str,
    downloaded_at: str,
) -> tuple[list[AnsmRow], ParseReport]:
    """Parse the ANSM Thesaurus PDF at ``path`` (headings from font size)."""
    pages, mismatches = read_pdf_tagged_pages(path)
    return parse_ansm_tagged_pages(
        pages,
        version,
        version_note,
        mismatches,
        source_url=source_url,
        downloaded_at=downloaded_at,
    )


def rows_to_csv_text(rows: Sequence[AnsmRow]) -> str:
    """Return the rows as CSV text (header + one line per row, source order)."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(CSV_COLUMNS)
    for row in rows:
        writer.writerow(
            [
                row.drug_a,
                row.drug_a_note,
                row.drug_b,
                row.level_raw,
                row.level,
                row.description,
                str(row.source_page),
                row.version,
                row.version_note,
                row.source_url,
                row.downloaded_at,
            ]
        )
    return buffer.getvalue()
