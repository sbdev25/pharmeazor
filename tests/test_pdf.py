"""Tests for pharmeazor.convert.pdf.

All PDFs are built inside the tests with PyMuPDF.
All text is fictional and has no medical meaning.
"""

from __future__ import annotations

import io
from pathlib import Path

import pymupdf
import pytest
from PIL import Image

from pharmeazor.convert.pdf import (
    PAGE_MARKER_RE,
    CorruptPdfError,
    EmptyPdfError,
    EncryptedPdfError,
    NotAPdfError,
    PdfNotFoundError,
    ScannedPdfError,
    convert_pdf,
    detect_page_kinds,
    detect_pdf_kind,
    extract_tables,
    split_pages,
)
# Fictional sentences, each well above MIN_TEXT_CHARS (30).
TEXT_1 = "Exemple fictif : prendre 3 g par jour " "pendant 5 jours."
TEXT_2 = "Deuxieme page fictive : 500 mg deux fois " "par jour, 10 comprimes."
TEXT_3 = "Troisieme page fictive : duree maximale " "7 jours, 1 g par prise."


def _image_bytes() -> bytes:
    """A blank white PNG."""
    buffer = io.BytesIO()
    Image.new("RGB", (300, 300), "white").save(
        buffer,
        format="PNG",
    )
    return buffer.getvalue()


def make_pdf(
    path: Path,
    pages: list[str | None],
    **save_options: object,
) -> Path:
    """Build a PDF. None represents an image-only page."""
    doc = pymupdf.open()

    for content in pages:
        page = doc.new_page()

        if content is None:
            page.insert_image(
                page.rect,
                stream=_image_bytes(),
            )
        else:
            page.insert_text(
                (72, 100),
                content,
                fontsize=11,
            )

    doc.save(str(path), **save_options)
    doc.close()

    return path


# ---------- text PDF ----------


def test_text_pdf_has_marker_and_exact_text(
    tmp_path: Path,
) -> None:
    pdf = make_pdf(tmp_path / "text.pdf", [TEXT_1])

    output = convert_pdf(pdf)

    assert output.startswith("[[PAGE 1]]\n")
    assert TEXT_1 in output
    assert detect_pdf_kind(pdf) == "pdf-text"


def test_numbers_and_units_are_unchanged(
    tmp_path: Path,
) -> None:
    pdf = make_pdf(
        tmp_path / "numbers.pdf",
        [TEXT_1, TEXT_2],
    )

    output = convert_pdf(pdf)

    for expected in (
        "3 g",
        "5 jours",
        "500 mg",
        "10 comprimes",
    ):
        assert expected in output


def test_accents_are_kept(tmp_path: Path) -> None:
    text = "Texte fictif accentué : été, à jeun, " "2 fois par jour."

    pdf = make_pdf(tmp_path / "accents.pdf", [text])

    assert text in convert_pdf(pdf)


# ---------- several pages ----------


def test_multi_page_numbering_and_order(
    tmp_path: Path,
) -> None:
    pdf = make_pdf(
        tmp_path / "three.pdf",
        [TEXT_1, TEXT_2, TEXT_3],
    )

    output = convert_pdf(pdf)

    assert PAGE_MARKER_RE.findall(output) == ["1", "2", "3"]

    assert output.index(TEXT_1) < output.index(TEXT_2) < output.index(TEXT_3)


def test_split_pages_returns_each_page_text(
    tmp_path: Path,
) -> None:
    pdf = make_pdf(
        tmp_path / "split.pdf",
        [TEXT_1, TEXT_2, TEXT_3],
    )

    pages = split_pages(convert_pdf(pdf))

    assert list(pages) == [1, 2, 3]
    assert TEXT_1 in pages[1]
    assert TEXT_2 not in pages[1]
    assert TEXT_2 in pages[2]
    assert TEXT_3 in pages[3]


# ---------- scan and mixed ----------


def test_image_only_pdf_is_scan(
    tmp_path: Path,
) -> None:
    pdf = make_pdf(tmp_path / "scan.pdf", [None])

    assert detect_pdf_kind(pdf) == "pdf-scan"
    assert detect_page_kinds(pdf) == ["scan"]

    with pytest.raises(ScannedPdfError) as info:
        convert_pdf(pdf)

    assert info.value.scan_pages == [1]
    assert info.value.total_pages == 1


def test_mixed_pdf_is_mixed(
    tmp_path: Path,
) -> None:
    pdf = make_pdf(
        tmp_path / "mixed.pdf",
        [TEXT_1, None, TEXT_3],
    )

    assert detect_pdf_kind(pdf) == "mixed"
    assert detect_page_kinds(pdf) == [
        "text",
        "scan",
        "text",
    ]

    with pytest.raises(ScannedPdfError) as info:
        convert_pdf(pdf)

    assert info.value.scan_pages == [2]
    assert info.value.total_pages == 3


def test_full_page_image_with_hidden_text_is_scan(
    tmp_path: Path,
) -> None:
    doc = pymupdf.open()
    page = doc.new_page()

    page.insert_image(
        page.rect,
        stream=_image_bytes(),
    )

    page.insert_text(
        (72, 100),
        TEXT_1,
        fontsize=11,
        fill_opacity=0,
    )

    pdf = tmp_path / "hidden_text.pdf"
    doc.save(str(pdf))
    doc.close()

    assert detect_page_kinds(pdf) == ["scan"]
    assert detect_pdf_kind(pdf) == "pdf-scan"

    with pytest.raises(ScannedPdfError):
        convert_pdf(pdf)


def test_small_image_does_not_trigger_scan_classification(
    tmp_path: Path,
) -> None:
    doc = pymupdf.open()
    page = doc.new_page()

    page.insert_text(
        (72, 100),
        TEXT_1,
        fontsize=11,
    )

    page.insert_image(
        pymupdf.Rect(20, 20, 50, 50),
        stream=_image_bytes(),
    )

    pdf = tmp_path / "small_image.pdf"
    doc.save(str(pdf))
    doc.close()

    assert detect_page_kinds(pdf) == ["text"]


# ---------- errors ----------


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(PdfNotFoundError):
        convert_pdf(tmp_path / "does_not_exist.pdf")


def test_non_pdf_file_with_pdf_extension(
    tmp_path: Path,
) -> None:
    fake = tmp_path / "fake.pdf"
    fake.write_text(
        "This is plain text, not a PDF.",
        encoding="utf-8",
    )

    with pytest.raises(NotAPdfError):
        convert_pdf(fake)

    with pytest.raises(NotAPdfError):
        detect_pdf_kind(fake)


def test_corrupt_pdf(tmp_path: Path) -> None:
    bad = tmp_path / "corrupt.pdf"
    bad.write_bytes(b"%PDF-1.4\nthis is not a real pdf body\n")

    with pytest.raises((CorruptPdfError, EmptyPdfError)):
        convert_pdf(bad)


def test_encrypted_pdf(tmp_path: Path) -> None:
    pdf = make_pdf(
        tmp_path / "locked.pdf",
        [TEXT_1],
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        user_pw="fictional-user-pw",
        owner_pw="fictional-owner-pw",
    )

    with pytest.raises(EncryptedPdfError):
        convert_pdf(pdf)


# ---------- tables helper ----------


def test_extract_tables_rejects_page_out_of_range(
    tmp_path: Path,
) -> None:
    pdf = make_pdf(tmp_path / "one.pdf", [TEXT_1])

    with pytest.raises(ValueError):
        extract_tables(pdf, 5)


def test_full_page_image_with_render_mode_3_text_is_scan(tmp_path):
    pdf_path = tmp_path / "hidden_render_mode.pdf"

    doc = pymupdf.open()
    page = doc.new_page()

    image = Image.new("RGB", (100, 100), "white")
    image_path = tmp_path / "page.png"
    image.save(image_path)

    page.insert_image(page.rect, filename=str(image_path))
    page.insert_text(
        (72, 100),
        "This is a sufficiently long invisible text for testing.",
        fontsize=12,
        render_mode=3,
    )

    doc.save(pdf_path)
    doc.close()

    assert detect_page_kinds(pdf_path) == ["scan"]


def test_full_page_image_with_visible_text_is_text(tmp_path):
    pdf_path = tmp_path / "visible_text.pdf"

    doc = pymupdf.open()
    page = doc.new_page()

    image = Image.new("RGB", (100, 100), "white")
    image_path = tmp_path / "page.png"
    image.save(image_path)

    page.insert_image(page.rect, filename=str(image_path))
    page.insert_text(
        (72, 100),
        "This is a sufficiently long visible text for testing.",
        fontsize=12,
    )

    doc.save(pdf_path)
    doc.close()

    assert detect_page_kinds(pdf_path) == ["text"]