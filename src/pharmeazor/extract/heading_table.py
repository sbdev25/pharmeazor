"""Known RCP headings, used to recognise section starts and boundaries.

Titles are stored in normalised form (lowercase, no accents, plain
apostrophes) because they are only used for matching. Edit this list to add
or correct a heading; nothing else needs to change.
"""

from __future__ import annotations

from dataclasses import dataclass

from pharmeazor.extract.models import SectionName


@dataclass(frozen=True)
class HeadingEntry:
    number: str
    title: str  # normalised form
    name: SectionName | None = None  # None: boundary only, not a target


HEADING_TABLE: tuple[HeadingEntry, ...] = (
    HeadingEntry("4.1", "indications therapeutiques", "indications"),
    HeadingEntry("4.2", "posologie et mode d'administration", "posology"),
    HeadingEntry("4.3", "contre-indications", "contraindications"),
    HeadingEntry("4.4", "mises en garde speciales et precautions d'emploi"),
    HeadingEntry(
        "4.5",
        "interactions avec d'autres medicaments et autres formes d'interactions",
        "interactions",
    ),
    HeadingEntry("4.6", "fertilite, grossesse et allaitement"),
    HeadingEntry(
        "4.7",
        "effets sur l'aptitude a conduire des vehicules et a utiliser des machines",
    ),
    HeadingEntry("4.8", "effets indesirables", "adverse_effects"),
    HeadingEntry("4.9", "surdosage"),
    HeadingEntry("5.1", "proprietes pharmacodynamiques"),
)

HEADINGS_BY_PAIR: dict[tuple[str, str], HeadingEntry] = {
    (entry.number, entry.title): entry for entry in HEADING_TABLE
}
HEADINGS_BY_TITLE: dict[str, HeadingEntry] = {entry.title: entry for entry in HEADING_TABLE}
