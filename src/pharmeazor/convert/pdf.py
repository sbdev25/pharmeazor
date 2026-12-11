# src/pharmeazor/convert/pdf.py
"""PDF to text conversion with page markers.

Public interface (stable, used by M1's storage layer, M2 and M3):

    convert_pdf(path) -> str            text with "[[PAGE n]]" markers
    detect_pdf_kind(path) -> str        "pdf-text" | "pdf-scan" | "mixed"

Helpers for later weeks and for ocr.py (Task 3):

    detect_page_kinds(path) -> list     "text" or "scan" for each page
    split_pages(text) -> dict           parse the markers back into pages
    extract_tables(path, page_number)   table cells (pdfplumber)

The original wording is never changed here: no cleaning, no paraphrase,
no change to digits or units. Cleaning belongs to clean.py.

Scanned pages are NOT converted here. convert_pdf raises ScannedPdfError
and the caller routes the file to ocr_pdf (Task 3).

About "mixed" (some pages text, some pages scan): DocumentRecord.format
has no "mixed" value. Suggested rule for M1: store "pdf-scan" for a mixed
file, because it needs OCR. ocr_pdf will keep the embedded text on text
pages and OCR only the scan pages.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Literal

import pymupdf

logger = logging.getLogger(__name__)

# A page is "text" if its text layer has at least this many non-whitespace
# characters. True scans have 0. Scanner apps may add a 5-20 character
# watermark or footer, so 30 sits above that noise. Tune it on real PDFs by
# comparing the per-page counts of text pages and scan pages (see Step 4).
MIN_TEXT_CHARS = 30

# A large image covering most of a page is a strong scan indicator.
# Small logos and icons should not trigger OCR.
MIN_PAGE_IMAGE_COVERAGE = 0.50

# Page marker: on its own line, before the text of each page.
# n is 1-based and is the physical page index (as in a PDF viewer),
# not the printed page label. Parse it only with PAGE_MARKER_RE.
PAGE_MARKER_TEMPLATE = "[[PAGE {n}]]"
PAGE_MARKER_RE = re.compile(r"^\[\[PAGE (\d+)\]\]$\n?", re.MULTILINE)

_PDF_HEADER = b"%PDF-"
_HEADER_SCAN_BYTES = 1024  # the PDF spec allows the header within 1024 bytes

PageKind = Literal["text", "scan"]
PdfKind = Literal["pdf-text", "pdf-scan", "mixed"]


class PdfError(Exception):
    """Base class for all errors raised by this module."""


class PdfNotFoundError(PdfError, FileNotFoundError):
    """The path does not point to an existing file."""


class NotAPdfError(PdfError):
    """The file does not start with a PDF header."""


class EncryptedPdfError(PdfError):
    """The PDF needs a password that we do not have."""


class CorruptPdfError(PdfError):
    """The PDF has a valid header but cannot be read."""


class EmptyPdfError(PdfError):
    """The PDF has no pages."""


class ScannedPdfError(PdfError):
    """Some pages have no usable text layer and need OCR.

    Attributes:
        path: the PDF file.
        scan_pages: 1-based numbers of the pages that need OCR.
        total_pages: number of pages in the PDF.
    """

    def __init__(self, path: Path, scan_pages: list[int], total_pages: int) -> None:
        self.path = path
        self.scan_pages = scan_pages
        self.total_pages = total_pages
        super().__init__(
            f"{path}: {len(scan_pages)} of {total_pages} pages have no text layer "
            f"(pages {scan_pages}); use ocr_pdf()"
        )


def _check_pdf_file(path: str | Path) -> Path:
    """Check that the file exists and starts with a PDF header.

    PyMuPDF can open many non-PDF formats based on the file extension, so
    we check the header bytes ourselves.
    """
    pdf_path = Path(path)
    if not pdf_path.is_file():
        raise PdfNotFoundError(f"PDF file not found: {pdf_path}")
    with pdf_path.open("rb") as handle:
        head = handle.read(_HEADER_SCAN_BYTES)
    if _PDF_HEADER not in head:
        raise NotAPdfError(f"Not a PDF file (no %PDF- header): {pdf_path}")
    return pdf_path


def _open_document(path: str | Path) -> tuple[Path, pymupdf.Document]:
    """Open a PDF with PyMuPDF and turn failures into our own exceptions.

    The caller must close the document (use contextlib.closing).
    """
    pdf_path = _check_pdf_file(path)
    try:
        doc = pymupdf.open(str(pdf_path))
    except Exception as exc:  # PyMuPDF raises several exception types
        raise CorruptPdfError(f"Cannot read PDF: {pdf_path} ({exc})") from exc
    # needs_pass is True only when a password is really required. Some PDFs
    # are "encrypted" but open with an empty password; those are readable.
    if doc.needs_pass:
        doc.close()
        raise EncryptedPdfError(f"PDF is password-protected: {pdf_path}")
    if doc.page_count == 0:
        doc.close()
        raise EmptyPdfError(f"PDF has no pages: {pdf_path}")
    return pdf_path, doc


def _count_non_whitespace(text: str) -> int:
    return sum(1 for char in text if not char.isspace())


def _classify(text: str) -> PageKind:
    return "text" if _count_non_whitespace(text) >= MIN_TEXT_CHARS else "scan"


def _page_image_coverage(page: pymupdf.Page) -> float:
    """Estimate how much of the page is covered by placed images."""
    page_area = page.rect.get_area()
    if page_area <= 0:
        return 0.0

    image_area = 0.0
    for image in page.get_images(full=True):
        xref = image[0]
        if not xref:
            continue

        for rect in page.get_image_rects(xref):
            visible_rect = rect & page.rect
            if not visible_rect.is_empty:
                image_area += visible_rect.get_area()

    return min(image_area / page_area, 1.0)


def _has_visible_text(page: pymupdf.Page) -> bool:
    """Return True if the page contains at least one visible text span.

    Requires a PyMuPDF version whose text spans expose the ``alpha`` field.
    """
    data = page.get_text("dict")
    for block in data["blocks"]:
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                text = span.get("text", "").strip()
                if not text:
                    continue

                alpha = span.get("alpha")
                if alpha is None:
                    raise RuntimeError(
                        "Incompatible PyMuPDF version: text spans must expose "
                        "the 'alpha' field. Please upgrade PyMuPDF."
                    )

                if alpha > 0:
                    return True

    return False


def read_pages(path: str | Path) -> tuple[Path, list[str]]:
    """Return the path and the raw text layer of every page, unchanged."""
    pdf_path, doc = _open_document(path)
    try:
        return pdf_path, [page.get_text("text") for page in doc]
    except Exception as exc:
        raise CorruptPdfError(f"Cannot extract text: {pdf_path} ({exc})") from exc
    finally:
        doc.close()


def detect_page_kinds(path: str | Path) -> list[PageKind]:
    """Return "text" or "scan" for each page (index 0 is page 1).

    Pages with a large image and only invisible OCR text are classified
    as "scan", even if their extracted text exceeds MIN_TEXT_CHARS.
    """
    pdf_path, doc = _open_document(path)
    try:
        kinds: list[PageKind] = []

        for page in doc:
            text = page.get_text("text")

            # No meaningful text layer: definitely a scan.
            if _count_non_whitespace(text) < MIN_TEXT_CHARS:
                kinds.append("scan")
                continue

            image_coverage = _page_image_coverage(page)
            has_visible_text = _has_visible_text(page)

            # A large page image combined with an invisible text layer
            # indicates a scanned page with hidden OCR text.
            if image_coverage >= MIN_PAGE_IMAGE_COVERAGE and not has_visible_text:
                kinds.append("scan")
            else:
                kinds.append("text")

        return kinds
    except Exception as exc:
        raise CorruptPdfError(f"Cannot classify PDF pages: {pdf_path} ({exc})") from exc
    finally:
        doc.close()


def detect_pdf_kind(path: str | Path) -> PdfKind:
    """Classify a whole PDF.

    Returns:
        "pdf-text": every page has a usable text layer.
        "pdf-scan": no page has a usable text layer.
        "mixed": some pages are text and some are scans.
    """
    kinds = detect_page_kinds(path)
    if all(kind == "text" for kind in kinds):
        return "pdf-text"
    if all(kind == "scan" for kind in kinds):
        return "pdf-scan"
    return "mixed"


def convert_pdf(path: str | Path) -> str:
    """Extract the text of a text PDF, with a page marker before each page.

    Output format:

        [[PAGE 1]]
        text of page 1
        [[PAGE 2]]
        text of page 2

    The page text is exactly what PyMuPDF returns. The only possible
    addition is one final newline when a page's text does not end with one,
    so that each marker starts on its own line.

    Raises:
        PdfNotFoundError, NotAPdfError, EncryptedPdfError, CorruptPdfError,
        EmptyPdfError: the file cannot be used.
        ScannedPdfError: at least one page needs OCR, including pages with
        a large page image and an invisible OCR text layer. The caller
        should call ocr_pdf instead (see detect_pdf_kind).
    """
    pdf_path, texts = read_pages(path)

    # The PDF is opened again by detect_page_kinds to inspect image coverage
    # and text visibility. This is acceptable for now.
    kinds = detect_page_kinds(pdf_path)
    scan_pages = [number for number, kind in enumerate(kinds, start=1) if kind == "scan"]
    if scan_pages:
        logger.warning("%s: scan pages %s", pdf_path, scan_pages)
        raise ScannedPdfError(pdf_path, scan_pages, len(texts))

    blocks: list[str] = []
    for number, text in enumerate(texts, start=1):
        if not text.endswith("\n"):
            text += "\n"
        blocks.append(PAGE_MARKER_TEMPLATE.format(n=number) + "\n" + text)
    logger.info("%s: converted %d pages", pdf_path, len(texts))
    return "".join(blocks)


def split_pages(text: str) -> dict[int, str]:
    """Parse text produced by convert_pdf (or ocr_pdf) back into pages.

    Returns a dict {page_number: page_text}, in page order.
    """
    matches = list(PAGE_MARKER_RE.finditer(text))
    pages: dict[int, str] = {}
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        pages[int(match.group(1))] = text[match.end() : end]
    return pages


def extract_tables(path: str | Path, page_number: int) -> list[list[list[str | None]]]:
    """Extract tables from one page with pdfplumber (page_number is 1-based).

    pdfplumber detects cell grids, so it is better than PyMuPDF's plain text
    for dose tables and interaction tables. It is NOT used by convert_pdf.
    Cells are returned unchanged; empty cells are None.
    """
    import pdfplumber  # imported here: only this helper needs it

    pdf_path = _check_pdf_file(path)
    try:
        with pdfplumber.open(pdf_path) as pdf:
            if not 1 <= page_number <= len(pdf.pages):
                raise ValueError(f"page_number {page_number} out of range 1..{len(pdf.pages)}")
            return pdf.pages[page_number - 1].extract_tables()
    except ValueError:
        raise
    except Exception as exc:
        raise CorruptPdfError(f"Cannot read tables: {pdf_path} ({exc})") from exc
