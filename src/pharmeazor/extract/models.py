"""Output models of the section splitter.

Provenance is not copied here: a result refers to its document by doc_id and
the source details stay on DocumentRecord.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

SectionName = Literal[
    "indications",
    "contraindications",
    "posology",
    "interactions",
    "adverse_effects",
]
SectionMethod = Literal["numbered", "title"]


class PageText(BaseModel):
    """A slice of the original text that lies on one physical page."""

    model_config = ConfigDict(extra="forbid")

    page: int = Field(ge=1)  # 1-based physical page, as in [[PAGE n]]
    text: str  # exact slice of the original, page markers excluded


class Section(BaseModel):
    """One section found in a document. Text is the body only."""

    model_config = ConfigDict(extra="forbid")

    name: SectionName
    matched_heading: str  # the heading line as written in the document
    heading_page: int = Field(ge=1)
    method: SectionMethod
    pieces: list[PageText] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_pages_increase(self) -> Section:
        pages = [piece.page for piece in self.pieces]
        if any(later <= earlier for earlier, later in zip(pages, pages[1:], strict=False)):
            raise ValueError("piece pages must be strictly increasing")
        return self

    @property
    def text(self) -> str:
        """Body text with page markers excluded."""
        return "".join(piece.text for piece in self.pieces)

    @property
    def start_page(self) -> int:
        return self.pieces[0].page if self.pieces else self.heading_page

    @property
    def end_page(self) -> int:
        return self.pieces[-1].page if self.pieces else self.heading_page


class SectionResult(BaseModel):
    """Sections found in one document, plus the ones that were not found."""

    model_config = ConfigDict(extra="forbid")

    doc_id: str | None = None
    sections: list[Section] = Field(default_factory=list)
    not_found: list[SectionName] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_names(self) -> SectionResult:
        found = [section.name for section in self.sections]
        if len(found) != len(set(found)):
            raise ValueError("a section name appears more than once")
        overlap = set(found) & set(self.not_found)
        if overlap:
            raise ValueError(f"sections both found and not found: {sorted(overlap)}")
        return self

    def get(self, name: SectionName) -> Section | None:
        for section in self.sections:
            if section.name == name:
                return section
        return None
