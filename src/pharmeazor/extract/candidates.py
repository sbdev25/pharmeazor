"""Find every line of a document that strictly matches a known heading.

This step only recognises headings. It does not choose between duplicates and
does not care about the order in which headings appear.
"""

from __future__ import annotations

from dataclasses import dataclass

from pharmeazor.extract.heading_table import (
    HEADINGS_BY_PAIR,
    HEADINGS_BY_TITLE,
    HeadingEntry,
)
from pharmeazor.extract.headings import parse_heading_line
from pharmeazor.extract.models import SectionMethod


@dataclass(frozen=True)
class Candidate:
    entry: HeadingEntry
    method: SectionMethod
    page: int
    heading_start: int  # offset of the heading line in that page's text
    body_start: int  # offset just after the heading line's newline
    raw_line: str  # heading line as written, surrounding whitespace removed


def find_candidates(pages: dict[int, str]) -> list[Candidate]:
    """Return heading candidates in document order.

    A numbered line must match a (number, title) pair of the table. An
    unnumbered line must match a full title. Anything else is ignored.
    """
    found: list[Candidate] = []
    for page in sorted(pages):
        text = pages[page]
        offset = 0
        for line in text.split("\n"):
            line_end = offset + len(line)
            number, title = parse_heading_line(line)
            if number is not None:
                entry = HEADINGS_BY_PAIR.get((number, title))
                method: SectionMethod = "numbered"
            else:
                entry = HEADINGS_BY_TITLE.get(title)
                method = "title"
            if entry is not None:
                found.append(
                    Candidate(
                        entry=entry,
                        method=method,
                        page=page,
                        heading_start=offset,
                        body_start=min(line_end + 1, len(text)),
                        raw_line=line.strip(),
                    )
                )
            offset = line_end + 1
    return found
