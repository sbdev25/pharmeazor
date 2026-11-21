"""Cut the requested sections out of a converted document.

Pipeline: split_pages -> find_candidates -> resolve_candidates -> cut bodies.
Section text is always sliced from the original page strings, so the original
wording is never altered (no cleaning, no re-joining of hyphenated words).
"""

from __future__ import annotations

import logging

from pharmeazor.convert.pdf import PAGE_MARKER_RE, split_pages
from pharmeazor.extract.candidates import (
    Candidate,
    find_candidates,
    resolve_candidates,
)
from pharmeazor.extract.models import PageText, Section, SectionName, SectionResult

logger = logging.getLogger(__name__)

REQUIRED_SECTIONS: tuple[SectionName, ...] = (
    "indications",
    "contraindications",
    "posology",
    "interactions",
)


def _cut_pieces(pages: dict[int, str], start: Candidate, end: Candidate | None) -> list[PageText]:
    """Slice the body between a heading and the next one, page by page."""
    last_page = end.page if end is not None else max(pages)
    pieces: list[PageText] = []
    for page in sorted(pages):
        if page < start.page or page > last_page:
            continue
        text = pages[page]
        begin = start.body_start if page == start.page else 0
        stop = end.heading_start if end is not None and page == end.page else len(text)
        chunk = text[begin:stop]
        if chunk:
            pieces.append(PageText(page=page, text=chunk))
    return pieces


def find_sections(
    text: str,
    doc_id: str | None = None,
    names: tuple[SectionName, ...] = REQUIRED_SECTIONS,
) -> SectionResult:
    """Find the requested sections in text produced by convert_pdf or ocr_pdf.

    Every requested name ends up either in `sections` or in `not_found`.
    Nothing is guessed: a missing or ambiguous heading means not found.
    """
    wanted = list(dict.fromkeys(names))
    first_marker = PAGE_MARKER_RE.search(text)
    pages = split_pages(text)
    if first_marker is None or not pages:
        message = "no page markers found; no section extracted"
        logger.warning("%s (doc_id=%s)", message, doc_id)
        return SectionResult(doc_id=doc_id, not_found=wanted, warnings=[message])

    warnings: list[str] = []
    if text[: first_marker.start()].strip():
        warnings.append("text before the first page marker was ignored")

    resolution = resolve_candidates(find_candidates(pages))
    kept = resolution.candidates
    warnings.extend(
        warning
        for warning in resolution.warnings
        if any(warning.startswith(f"{name}:") for name in wanted)
    )

    sections: list[Section] = []
    not_found: list[SectionName] = []
    for name in wanted:
        if name in resolution.ambiguous:
            not_found.append(name)
            continue
        positions = [i for i, candidate in enumerate(kept) if candidate.entry.name == name]
        if not positions:
            not_found.append(name)
            continue
        index = positions[0]
        start = kept[index]
        end = kept[index + 1] if index + 1 < len(kept) else None
        pieces = _cut_pieces(pages, start, end)
        if end is None:
            warnings.append(f"{name}: no heading follows; section runs to the end of the document")
        if not "".join(piece.text for piece in pieces).strip():
            warnings.append(f"{name}: heading found but the section body is empty")
        sections.append(
            Section(
                name=name,
                matched_heading=start.raw_line,
                heading_page=start.page,
                method=start.method,
                pieces=pieces,
            )
        )
    return SectionResult(doc_id=doc_id, sections=sections, not_found=not_found, warnings=warnings)
