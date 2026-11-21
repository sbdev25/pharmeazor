"""Find the lines of a document that match a known heading, then resolve
duplicates.

find_candidates only recognises headings: it ignores table order and never
rejects a heading because of where it appears. resolve_candidates then deals
with duplicates conservatively.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from pharmeazor.extract.heading_table import (
    HEADINGS_BY_NUMBER,
    HEADINGS_BY_TITLE,
    HeadingEntry,
)
from pharmeazor.extract.headings import parse_heading_line
from pharmeazor.extract.models import SectionMethod, SectionName


@dataclass(frozen=True)
class Candidate:
    entry: HeadingEntry
    method: SectionMethod
    page: int
    heading_start: int  # offset of the heading line in that page's text
    body_start: int  # offset just after the heading line's newline
    raw_line: str  # heading line as written, surrounding whitespace removed
    title_exact: bool  # True when the whole title equals the table title


@dataclass(frozen=True)
class Resolution:
    candidates: list[Candidate]  # kept, in document order (all are boundaries)
    ambiguous: dict[SectionName, list[Candidate]]  # targets not to extract
    warnings: list[str]


def _match_line(line: str) -> tuple[HeadingEntry, SectionMethod, bool] | None:
    number, title = parse_heading_line(line)
    if number is not None:
        entry = HEADINGS_BY_NUMBER.get(number)
        if entry is None or not title.startswith(entry.stems):
            return None
        return entry, "numbered", title == entry.title
    entry = HEADINGS_BY_TITLE.get(title)
    if entry is None:
        return None
    return entry, "title", True


def find_candidates(pages: dict[int, str]) -> list[Candidate]:
    """Return heading candidates in document order.

    Numbered line: the number must be in the table and the title must open
    with one of the entry's stems. Unnumbered line: the whole title must
    match. Anything else is ignored.
    """
    found: list[Candidate] = []
    for page in sorted(pages):
        text = pages[page]
        offset = 0
        for line in text.split("\n"):
            line_end = offset + len(line)
            match = _match_line(line)
            if match is not None:
                entry, method, exact = match
                found.append(
                    Candidate(
                        entry=entry,
                        method=method,
                        page=page,
                        heading_start=offset,
                        body_start=min(line_end + 1, len(text)),
                        raw_line=line.strip(),
                        title_exact=exact,
                    )
                )
            offset = line_end + 1
    return found


def resolve_candidates(candidates: list[Candidate]) -> Resolution:
    """Drop redundant title-only candidates and flag ambiguous targets.

    1. If a heading has a numbered candidate, its title-only candidates are
       dropped (they are usually repeats of the title).
    2. If a target heading still has several candidates, it is reported in
       `ambiguous` with a warning and must not be extracted.
    Every kept candidate stays in the list, so it still ends the section
    before it.
    """
    numbered = {c.entry.number for c in candidates if c.method == "numbered"}
    kept = [c for c in candidates if not (c.method == "title" and c.entry.number in numbered)]
    groups: dict[str, list[Candidate]] = defaultdict(list)
    for candidate in kept:
        groups[candidate.entry.number].append(candidate)

    ambiguous: dict[SectionName, list[Candidate]] = {}
    warnings: list[str] = []
    for group in groups.values():
        name = group[0].entry.name
        if name is not None and len(group) > 1:
            ambiguous[name] = group
            places = ", ".join(f"p{c.page} {c.method}" for c in group)
            warnings.append(
                f"{name}: {len(group)} candidate headings of the same kind "
                f"({places}); section not extracted"
            )
    return Resolution(candidates=kept, ambiguous=ambiguous, warnings=warnings)
