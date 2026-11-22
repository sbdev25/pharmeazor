import pytest
from pydantic import ValidationError

from pharmeazor.extract.models import PageText, Section, SectionResult


def make_section(name: str = "posology") -> Section:
    return Section(
        name=name,
        matched_heading="4.2. Posologie et mode d'administration :",
        heading_page=2,
        method="numbered",
        pieces=[
            PageText(page=2, text="Premiere ligne.\n"),
            PageText(page=3, text="Suite sur la page 3.\n"),
        ],
    )


def test_text_joins_pieces_without_markers() -> None:
    section = make_section()
    assert section.text == "Premiere ligne.\nSuite sur la page 3.\n"
    assert "[[PAGE" not in section.text


def test_start_and_end_pages_come_from_pieces() -> None:
    section = make_section()
    assert section.start_page == 2
    assert section.end_page == 3


def test_empty_body_falls_back_to_heading_page() -> None:
    section = Section(
        name="interactions",
        matched_heading="Interactions",
        heading_page=5,
        method="title",
    )
    assert section.text == ""
    assert section.start_page == 5
    assert section.end_page == 5


def test_page_must_be_positive() -> None:
    with pytest.raises(ValidationError):
        PageText(page=0, text="x")


def test_piece_pages_must_increase() -> None:
    with pytest.raises(ValidationError):
        Section(
            name="posology",
            matched_heading="Posologie",
            heading_page=1,
            method="title",
            pieces=[PageText(page=2, text="a"), PageText(page=2, text="b")],
        )


def test_unknown_section_name_is_rejected() -> None:
    with pytest.raises(ValidationError):
        make_section(name="pregnancy")


def test_extra_fields_are_rejected() -> None:
    with pytest.raises(ValidationError):
        PageText(page=1, text="x", confidence=0.9)


def test_result_doc_id_defaults_to_none() -> None:
    result = SectionResult()
    assert result.doc_id is None
    assert result.sections == []
    assert result.not_found == []


def test_result_get_returns_section_or_none() -> None:
    result = SectionResult(sections=[make_section()], not_found=["indications"])
    assert result.get("posology") is not None
    assert result.get("indications") is None


def test_result_rejects_duplicate_sections() -> None:
    with pytest.raises(ValidationError):
        SectionResult(sections=[make_section(), make_section()])


def test_result_rejects_name_both_found_and_not_found() -> None:
    with pytest.raises(ValidationError):
        SectionResult(sections=[make_section()], not_found=["posology"])


def test_result_warnings_default_to_empty_list() -> None:
    assert SectionResult().warnings == []


def test_result_keeps_warnings() -> None:
    message = "posology: two candidate headings (lines 12 and 40)"
    result = SectionResult(not_found=["posology"], warnings=[message])
    assert result.warnings == [message]
