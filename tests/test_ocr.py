# tests/test_ocr.py
"""Tests for pharmeazor.convert.ocr. All PDFs are built here; text is fictional.

Tests that need the Tesseract binary are skipped when it (or the French
pack) is missing.
"""

from __future__ import annotations

import os
from pathlib import Path

import pymupdf
import pytesseract
import pytest

from pharmeazor.convert import ocr
from pharmeazor.convert.ocr import (
    MissingLanguageError,
    OcrError,
    OcrFailedError,
    TesseractNotFoundError,
    ocr_pdf,
    ocr_pdf_with_report,
)
from pharmeazor.convert.pdf import (
    PAGE_MARKER_RE,
    NotAPdfError,
    PdfError,
    PdfNotFoundError,
    convert_pdf,
    read_pages,
    split_pages,
)

SAMPLE = "Echantillon fictif Zorvanex\nDose 3 g par prise\nDuree 5 jours maximum\nTexte de test"


def _tesseract_ok(langs: list[str]) -> bool:
    try:
        ocr._prepare_tesseract(langs)
    except Exception:
        return False
    return True


needs_tesseract = pytest.mark.skipif(
    not _tesseract_ok(["fra"]), reason="Tesseract or the 'fra' pack is not available"
)


def _build(path: Path, specs: list[tuple[str, str]]) -> Path:
    """Build a PDF. specs: ("text" | "scan", page text). Scan = image only."""
    doc = pymupdf.open()
    for kind, text in specs:
        if kind == "text":
            page = doc.new_page()
            page.insert_text((72, 100), text, fontsize=16)
        else:
            tmp = pymupdf.open()
            tmp_page = tmp.new_page()
            tmp_page.insert_text((72, 100), text, fontsize=16)
            pix = tmp_page.get_pixmap(dpi=300)
            tmp.close()
            page = doc.new_page()
            page.insert_image(page.rect, pixmap=pix)
    doc.save(str(path))
    doc.close()
    return path


def _norm(text: str) -> str:
    return " ".join(text.split())


# ---- tests that do not need Tesseract -------------------------------------


def test_ocr_errors_are_pdf_errors() -> None:
    for cls in (TesseractNotFoundError, MissingLanguageError, OcrFailedError):
        assert issubclass(cls, OcrError)
    assert issubclass(OcrError, PdfError)


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(PdfNotFoundError):
        ocr_pdf(tmp_path / "nope.pdf")


def test_not_a_pdf(tmp_path: Path) -> None:
    fake = tmp_path / "fake.pdf"
    fake.write_text("this is not a pdf", encoding="utf-8")
    with pytest.raises(NotAPdfError):
        ocr_pdf(fake)


def test_text_pdf_matches_convert_pdf_and_skips_tesseract(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pdf = _build(tmp_path / "t.pdf", [("text", SAMPLE), ("text", SAMPLE + " bis")])

    def boom() -> str:
        raise AssertionError("Tesseract must not be used for a text PDF")

    monkeypatch.setattr(ocr, "find_tesseract_cmd", boom)
    text, report = ocr_pdf_with_report(pdf)
    assert text == convert_pdf(pdf)
    assert [r.method for r in report] == ["embedded", "embedded"]
    assert all(r.mean_confidence is None for r in report)


def test_pages_out_of_range(tmp_path: Path) -> None:
    pdf = _build(tmp_path / "t.pdf", [("text", SAMPLE)])
    with pytest.raises(ValueError):
        ocr_pdf(pdf, pages=[9])


def test_missing_tesseract_binary(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pdf = _build(tmp_path / "s.pdf", [("scan", SAMPLE)])
    monkeypatch.setenv("TESSERACT_CMD", str(tmp_path / "no_tesseract.exe"))
    with pytest.raises(TesseractNotFoundError):
        ocr_pdf(pdf)


def test_page_failure_names_the_page(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pdf = _build(tmp_path / "s.pdf", [("text", SAMPLE), ("scan", SAMPLE)])
    monkeypatch.setattr(ocr, "_prepare_tesseract", lambda langs: "eng")

    def fail(*args: object, **kwargs: object) -> str:
        raise RuntimeError("simulated crash")

    monkeypatch.setattr(pytesseract, "image_to_string", fail)
    with pytest.raises(OcrFailedError) as info:
        ocr_pdf(pdf)
    assert info.value.page == 2


# ---- tests that need Tesseract --------------------------------------------


@needs_tesseract
def test_missing_language_pack(tmp_path: Path) -> None:
    pdf = _build(tmp_path / "s.pdf", [("scan", SAMPLE)])
    with pytest.raises(MissingLanguageError) as info:
        ocr_pdf(pdf, ["fra", "zzz"])
    assert info.value.missing == ["zzz"]


@needs_tesseract
def test_scan_page_text_and_numbers(tmp_path: Path) -> None:
    pdf = _build(tmp_path / "s.pdf", [("scan", SAMPLE)])
    text = _norm(ocr_pdf(pdf, ["fra"]))
    # Numbers and units must be exact on a clean image.
    assert "3 g" in text
    assert "5 jours" in text
    # Tolerance for the rest: most expected words must be found.
    words = _norm(SAMPLE).split()
    found = sum(1 for w in words if w in text)
    assert found / len(words) >= 0.8


@needs_tesseract
def test_markers_same_format_as_convert_pdf(tmp_path: Path) -> None:
    pdf = _build(tmp_path / "s.pdf", [("scan", SAMPLE)])
    text = ocr_pdf(pdf, ["fra"])
    assert text.startswith("[[PAGE 1]]\n")
    assert text.endswith("\n")
    assert len(PAGE_MARKER_RE.findall(text)) == 1
    assert list(split_pages(text)) == [1]


@needs_tesseract
def test_multi_page_order_and_report(tmp_path: Path) -> None:
    words = ["Alpha", "Bravo", "Charlie"]
    pdf = _build(tmp_path / "s.pdf", [("scan", f"Mot de test\n{w} fictif") for w in words])
    text, report = ocr_pdf_with_report(pdf, ["fra"])
    pages = split_pages(text)
    assert list(pages) == [1, 2, 3]
    for number, word in enumerate(words, start=1):
        assert word.lower() in pages[number].lower()
    assert [r.page for r in report] == [1, 2, 3]
    assert all(r.method == "ocr" for r in report)
    assert all(r.mean_confidence is not None for r in report)


@needs_tesseract
def test_mixed_pdf_keeps_embedded_text(tmp_path: Path) -> None:
    pdf = _build(
        tmp_path / "m.pdf",
        [("text", SAMPLE), ("scan", SAMPLE), ("text", SAMPLE + " fin")],
    )
    text, report = ocr_pdf_with_report(pdf, ["fra"])
    pages = split_pages(text)
    embedded = read_pages(pdf)[1]
    for number in (1, 3):
        expected = embedded[number - 1]
        if not expected.endswith("\n"):
            expected += "\n"
        assert pages[number] == expected
    assert "5 jours" in _norm(pages[2])
    assert [r.method for r in report] == ["embedded", "ocr", "embedded"]


@needs_tesseract
@pytest.mark.skipif(
    not (
        os.environ.get("PHARMEAZOR_ARABIC_FONT")
        and Path(os.environ["PHARMEAZOR_ARABIC_FONT"]).is_file()
        and _tesseract_ok(["fra", "ara"])
    ),
    reason="needs PHARMEAZOR_ARABIC_FONT (a .ttf with Arabic) and the 'ara' pack",
)
@needs_tesseract
def test_hidden_text_layer_uses_ocr(tmp_path: Path) -> None:
    # Create an image containing readable text.
    source = pymupdf.open()
    source_page = source.new_page()
    source_page.insert_text(
        (72, 100),
        SAMPLE,
        fontsize=16,
    )
    pix = source_page.get_pixmap(dpi=300)
    source.close()

    # Create a PDF with the image and an invisible text layer.
    doc = pymupdf.open()
    page = doc.new_page()

    page.insert_image(
        page.rect,
        pixmap=pix,
    )

    page.insert_text(
        (72, 100),
        SAMPLE,
        fontsize=16,
        fill_opacity=0,
    )

    pdf = tmp_path / "hidden_text.pdf"
    doc.save(str(pdf))
    doc.close()

    text, report = ocr_pdf_with_report(pdf, ["fra"])

    assert report[0].method == "ocr"
    assert "3 g" in _norm(text)
    assert "5 jours" in _norm(text)


def test_french_and_arabic_page(tmp_path: Path) -> None:
    font = os.environ["PHARMEAZOR_ARABIC_FONT"]
    tmp = pymupdf.open()
    page = tmp.new_page()
    page.insert_font(fontname="arf", fontfile=font)
    page.insert_text((72, 100), "Texte de test 5 jours", fontsize=18, fontname="arf")
    page.insert_text(
        (72, 160), "\u0646\u0635 \u062a\u062c\u0631\u064a\u0628\u064a", fontsize=22, fontname="arf"
    )
    pix = page.get_pixmap(dpi=300)
    tmp.close()
    doc = pymupdf.open()
    scan = doc.new_page()
    scan.insert_image(scan.rect, pixmap=pix)
    pdf = tmp_path / "ar.pdf"
    doc.save(str(pdf))
    doc.close()

    text = ocr_pdf(pdf, ["fra", "ara"])
    assert "5 jours" in _norm(text)
    assert any("\u0600" <= ch <= "\u06ff" for ch in text)
