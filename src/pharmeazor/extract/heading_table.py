"""Known RCP headings, used to recognise section starts and boundaries.

Two rules use this table (see candidates.py):
- a numbered line is accepted when its number is in the table and its title
  opens with one of the entry's stems;
- an unnumbered line is accepted only when its whole title equals the entry's
  title.

Titles and stems are stored in normalised form (lowercase, no accents, plain
apostrophes) because they are only used for matching. The stems come from the
17 ANPP development files. Do not extend them using held-out documents.
"""

from __future__ import annotations

from dataclasses import dataclass

from pharmeazor.extract.models import SectionName


@dataclass(frozen=True)
class HeadingEntry:
    number: str
    title: str  # normalised full title, used for unnumbered lines
    stems: tuple[str, ...]  # normalised openings accepted after the number
    name: SectionName | None = None  # None: boundary only, not a target


HEADING_TABLE: tuple[HeadingEntry, ...] = (
    HeadingEntry("4.1", "indications therapeutiques", ("indications",), "indications"),
    HeadingEntry("4.2", "posologie et mode d'administration", ("posologie",), "posology"),
    HeadingEntry("4.3", "contre-indications", ("contre-indications",), "contraindications"),
    HeadingEntry(
        "4.4",
        "mises en garde speciales et precautions d'emploi",
        ("mises en garde",),
    ),
    HeadingEntry(
        "4.5",
        "interactions avec d'autres medicaments et autres formes d'interactions",
        ("interactions",),
        "interactions",
    ),
    HeadingEntry(
        "4.6",
        "fertilite, grossesse et allaitement",
        ("fertilite", "grossesse"),
    ),
    HeadingEntry(
        "4.7",
        "effets sur l'aptitude a conduire des vehicules et a utiliser des machines",
        ("effets sur",),
    ),
    HeadingEntry("4.8", "effets indesirables", ("effets indesirables",), "adverse_effects"),
    HeadingEntry("4.9", "surdosage", ("surdosage",)),
    HeadingEntry("5.1", "proprietes pharmacodynamiques", ("proprietes pharmacodynamiques",)),
)

HEADINGS_BY_NUMBER: dict[str, HeadingEntry] = {entry.number: entry for entry in HEADING_TABLE}
HEADINGS_BY_TITLE: dict[str, HeadingEntry] = {entry.title: entry for entry in HEADING_TABLE}
