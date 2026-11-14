# tests/test_clean.py
"""Tests for convert/clean.py (part 4a). All text is fictional."""

from __future__ import annotations

import dataclasses
import re
from pathlib import Path

import pymupdf
import pytest

from pharmeazor.convert import clean as clean_module
from pharmeazor.convert.clean import (
    CLEAN_VERSION,
    CleanInvariantError,
    CleanOptions,
    CleanReport,
    clean_text,
    clean_text_with_report,
)
from pharmeazor.convert.ocr import TesseractNotFoundError, find_tesseract_cmd, ocr_pdf
from pharmeazor.convert.pdf import convert_pdf, split_pages

# --- sample inputs ---------------------------------------------------------

ARABIC = "\u0627\u0644\u062c\u0631\u0639\u0629 \u0663 \u0645\u0646\u200c\u0647\u0627 \u0661\u0662\n"

SAMPLES: dict[str, str] = {
    "empty": "",
    "whitespace_only": "   \n\n",
    "no_marker_no_newline": "abc 3 g",
    "hyphen_digits": "5-\n10 mg\n",
    "units": "3 g and 0,5 g and 1/2 and 2x3 j\n",
    "arabic_indic_digits": "\u0663 \u0661\u0662 5\n",
    "arabic_with_zwnj": ARABIC,
    "crlf_markers": "[[PAGE 1]]\r\nA 1  \r\n[[PAGE 2]]\r\nB 2\r\n",
    "empty_page": "[[PAGE 1]]\nx 1\n[[PAGE 2]]\n[[PAGE 3]]\ny 3\n",
    "trailing_blank_pages": "[[PAGE 1]]\nx\n\n\n\n\n[[PAGE 2]]\ny\n",
    "preamble_before_marker": "intro 5\n[[PAGE 1]]\nx 1\n",
    "marker_lookalike": "see [[PAGE 9]] here\n",
    "nbsp_and_ligature": "[[PAGE 1]]\nDose:\u00a03\u202fg  \n\n\n\n\nfin \ufb01 \ufb03\n",
    "shy_between_digits": "5\u00ad10 mg and 7\u200b8\n",
    "line_separator": "x\u2028y\n",
}


def _digits(text: str) -> list[str]:
    return re.findall(r"\d+", text)


# --- core properties -------------------------------------------------------


@pytest.mark.parametrize("name", list(SAMPLES))
def test_idempotent(name: str) -> None:
    once = clean_text(SAMPLES[name])
    assert clean_text(once) == once


@pytest.mark.parametrize("name", list(SAMPLES))
def test_second_pass_changes_nothing(name: str) -> None:
    once = clean_text(SAMPLES[name])
    _, report = clean_text_with_report(once)
    assert report.total_changes == 0


@pytest.mark.parametrize("name", list(SAMPLES))
def test_digit_sequence_invariant(name: str) -> None:
    """The rules themselves must keep digits (guard switched off here)."""
    text = SAMPLES[name]
    cleaned = clean_text(text, CleanOptions(check_invariants=False))
    assert _digits(cleaned) == _digits(text)


@pytest.mark.parametrize("name", list(SAMPLES))
def test_marker_numbers_preserved(name: str) -> None:
    text = SAMPLES[name]
    cleaned = clean_text(text)
    # PAGE_MARKER_RE needs "\n" endings, so compare on normalized input.
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    assert list(split_pages(cleaned)) == list(split_pages(normalized))


def test_deterministic() -> None:
    text = SAMPLES["nbsp_and_ligature"]
    assert clean_text(text) == clean_text(text)


def test_clean_version_is_exposed() -> None:
    assert CleanReport().version == CLEAN_VERSION == "1"


def test_options_are_frozen() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        CleanOptions().normalize_spaces = False  # type: ignore[misc]


# --- a: line endings -------------------------------------------------------


def test_newlines_on() -> None:
    cleaned, report = clean_text_with_report("a\r\nb\rc\n")
    assert cleaned == "a\nb\nc\n"
    assert report.line_endings_converted == 2


def test_newlines_off() -> None:
    text = "a\r\nb\rc\n"
    assert clean_text(text, CleanOptions(normalize_newlines=False)) == text


def test_crlf_with_markers() -> None:
    """CRLF text must give the same result as LF text (regression test)."""
    cleaned = clean_text(SAMPLES["crlf_markers"])
    assert cleaned == "[[PAGE 1]]\nA 1\n[[PAGE 2]]\nB 2\n"
    assert list(split_pages(cleaned)) == [1, 2]


def test_line_separator_is_not_a_line_break() -> None:
    assert clean_text("x\u2028y\n") == "x\u2028y\n"


# --- b: trailing spaces, blank lines, page endings --------------------------


def test_strip_trailing_on() -> None:
    cleaned, report = clean_text_with_report("a  \nb\t\n")
    assert cleaned == "a\nb\n"
    assert report.trailing_ws_lines == 2


def test_strip_trailing_off() -> None:
    text = "a  \nb\t\n"
    assert clean_text(text, CleanOptions(strip_trailing_whitespace=False)) == text


def test_leading_spaces_are_kept() -> None:
    assert clean_text("   3 g\n") == "   3 g\n"


def test_collapse_blank_lines_on() -> None:
    cleaned, report = clean_text_with_report("a\n\n\n\n\nb\n")
    assert cleaned == "a\n\n\nb\n"
    assert report.blank_lines_removed == 2


def test_collapse_blank_lines_off() -> None:
    text = "a\n\n\n\n\nb\n"
    assert clean_text(text, CleanOptions(collapse_blank_lines=False)) == text


def test_two_blank_lines_are_kept() -> None:
    assert clean_text("a\n\n\nb\n") == "a\n\n\nb\n"


def test_text_without_marker_gets_one_final_newline() -> None:
    assert clean_text("abc") == "abc\n"
    assert clean_text("") == ""


def test_page_endings() -> None:
    cleaned = clean_text(SAMPLES["trailing_blank_pages"])
    assert cleaned == "[[PAGE 1]]\nx\n[[PAGE 2]]\ny\n"


def test_empty_page_keeps_its_marker() -> None:
    cleaned = clean_text(SAMPLES["empty_page"])
    pages = split_pages(cleaned)
    assert list(pages) == [1, 2, 3]
    assert pages[2] == "\n"


def test_preamble_before_first_marker_is_kept() -> None:
    text = SAMPLES["preamble_before_marker"]
    assert clean_text(text) == text


def test_marker_lookalike_inside_a_line_is_text() -> None:
    cleaned, report = clean_text_with_report("see [[PAGE 9]] here\n")
    assert cleaned == "see [[PAGE 9]] here\n"
    assert report.pages == 0


def test_report_counts_pages() -> None:
    _, report = clean_text_with_report(SAMPLES["empty_page"])
    assert report.pages == 3


# --- c: invisible characters -----------------------------------------------


def test_invisible_on() -> None:
    cleaned, report = clean_text_with_report("x\u00ady\u200bz\ufeff\n")
    assert cleaned == "xyz\n"
    assert report.invisible_removed == 3


def test_invisible_off() -> None:
    text = "x\u00ady\n"
    assert clean_text(text, CleanOptions(remove_invisible=False)) == text


def test_invisible_between_digits_is_kept() -> None:
    cleaned, report = clean_text_with_report("5\u00ad10 mg\n")
    assert cleaned == "5\u00ad10 mg\n"
    assert report.invisible_removed == 0
    assert report.invisible_kept_between_digits == 1


def test_invisible_after_digit_but_before_letter_is_removed() -> None:
    assert clean_text("5\u00adg\n") == "5g\n"


# --- d: non-breaking spaces ------------------------------------------------


def test_nbsp_on() -> None:
    cleaned, report = clean_text_with_report("3\u00a0g\u202f:\n")
    assert cleaned == "3 g :\n"
    assert report.nbsp_replaced == 2


def test_nbsp_off() -> None:
    text = "3\u00a0g\n"
    assert clean_text(text, CleanOptions(normalize_spaces=False)) == text


# --- f: ligatures ----------------------------------------------------------


def test_ligatures_on() -> None:
    cleaned, report = clean_text_with_report("\ufb01n \ufb03x\n")
    assert cleaned == "fin ffix\n"
    assert report.ligatures_mapped == 2


def test_ligatures_off() -> None:
    text = "\ufb01n\n"
    assert clean_text(text, CleanOptions(map_ligatures=False)) == text


def test_no_global_nfkc() -> None:
    """Superscripts, fractions and micro sign must stay as they are."""
    text = "m\u00b2 \u00bd \u00b5g\n"
    assert clean_text(text) == text


def test_typographic_apostrophe_is_kept() -> None:
    text = "l\u2019effet\n"
    assert clean_text(text) == text


# --- Arabic ----------------------------------------------------------------


def test_arabic_is_unchanged_by_default() -> None:
    cleaned, report = clean_text_with_report(ARABIC)
    assert cleaned == ARABIC
    assert report.protected_controls_kept == 1  # the ZWNJ, counted not removed


def test_arabic_direction_marks_and_presentation_forms_are_kept() -> None:
    text = "\u200f\ufe8d\u0651\u0663\u200e\n"
    assert clean_text(text) == text


# --- guard -----------------------------------------------------------------


def test_guard_raises_when_a_digit_changes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clean_module, "_clean_block", lambda *args, **kwargs: "999\n")
    with pytest.raises(CleanInvariantError):
        clean_text("1 mg\n")
    assert clean_text("1 mg\n", CleanOptions(check_invariants=False)) == "999\n"


def test_total_changes_ignores_kept_characters() -> None:
    _, report = clean_text_with_report("5\u00ad10\n" + ARABIC)
    assert report.total_changes == 0


# --- round trips -----------------------------------------------------------


def _make_text_pdf(path: Path, pages: list[str]) -> None:
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((72, 100), text, fontsize=12)
    doc.save(str(path))
    doc.close()


def test_round_trip_text_pdf(tmp_path: Path) -> None:
    pdf = tmp_path / "text.pdf"
    _make_text_pdf(
        pdf,
        [
            "Fictional line one with the value 3 g and 0,5 g.\nSecond fictional line 2x3 days.",
            "Another fictional page with 12 units and 1/2 tablet in total.",
        ],
    )
    raw = convert_pdf(pdf)
    cleaned = clean_text(raw)
    assert list(split_pages(cleaned)) == [1, 2]
    assert _digits(cleaned) == _digits(raw)
    assert "3 g" in cleaned
    assert clean_text(cleaned) == cleaned


def _tesseract_available() -> bool:
    try:
        find_tesseract_cmd()
    except TesseractNotFoundError:
        return False
    return True


@pytest.mark.skipif(not _tesseract_available(), reason="Tesseract not installed")
def test_round_trip_scan_pdf(tmp_path: Path) -> None:
    source = pymupdf.open()
    page = source.new_page()
    page.insert_text((72, 120), "Fictional dose 3 g daily", fontsize=20)
    pix = page.get_pixmap(dpi=200)
    scan = pymupdf.open()
    scan_page = scan.new_page(width=page.rect.width, height=page.rect.height)
    scan_page.insert_image(scan_page.rect, pixmap=pix)
    pdf = tmp_path / "scan.pdf"
    scan.save(str(pdf))
    scan.close()
    source.close()

    raw = ocr_pdf(pdf, ["eng"])
    cleaned = clean_text(raw)
    assert list(split_pages(cleaned)) == [1]
    assert _digits(cleaned) == _digits(raw)
    assert clean_text(cleaned) == cleaned
