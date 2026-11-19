"""PDF to text conversion with page markers.

Public interface:
    convert_pdf(path) -> str
    detect_pdf_kind(path) -> str
    detect_page_kinds(path) -> list

The original wording is never changed here.
Cleaning belongs to clean.py.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Literal

import pymupdf

logger = logging.getLogger(__name__)

# A page needs at least this many non-whitespace characters
# to be considered a candidate text page.
MIN_TEXT_CHARS = 30

# A large image covering most of a page is a strong scan indicator.
# Small logos and icons should not trigger OCR.
MIN_PAGE_IMAGE_COVERAGE = 0.50

# Page marker.
PAGE_MARKER_TEMPLATE = "[[PAGE {n}]]"
PAGE_MARKER_RE = re.compile(
    r"^\[\[PAGE (\d+)\]\]\n?",
    re.MULTILINE,
)

_PDF_HEADER = b"%PDF-"
_HEADER_SCAN_BYTES = 1024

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
    """Some pages have no usable text layer and need OCR."""

    def __init__(
        self,
        path: Path,
        scan_pages: list[int],
        total_pages: int,
    ) -> None:
        self.path = path
        self.scan_pages = scan_pages
        self.total_pages = total_pages

        super().__init__(
            f"{path}: {len(scan_pages)} of {total_pages} pages "
            f"have no usable text layer (pages {scan_pages}); "
            "use ocr_pdf()"
        )


def _check_pdf_file(path: str | Path) -> Path:
    """Check that the file exists and starts with a PDF header."""
    pdf_path = Path(path)

    if not pdf_path.is_file():
        raise PdfNotFoundError(f"PDF file not found: {pdf_path}")

    with pdf_path.open("rb") as handle:
        head = handle.read(_HEADER_SCAN_BYTES)

    if _PDF_HEADER not in head:
        raise NotAPdfError(f"Not a PDF file (no %PDF- header): {pdf_path}")

    return pdf_path


def _open_document(
    path: str | Path,
) -> tuple[Path, pymupdf.Document]:
    """Open a PDF and convert failures into project exceptions."""
    pdf_path = _check_pdf_file(path)

    try:
        doc = pymupdf.open(str(pdf_path))
    except Exception as exc:
        raise CorruptPdfError(f"Cannot read PDF: {pdf_path} ({exc})") from exc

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
    """Basic text-length classification."""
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
    """Return True if the page contains at least one visible text span."""
    data = page.get_text("dict")

    for block in data["blocks"]:
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                if span.get("text", "").strip() and span.get("alpha", 255) > 0:
                    return True

    return False


def read_pages(path: str | Path) -> tuple[Path, list[str]]:
    """Return the path and raw text layer of every page, unchanged."""
    pdf_path, doc = _open_document(path)

    try:
        return pdf_path, [page.get_text("text") for page in doc]
    except Exception as exc:
        raise CorruptPdfError(f"Cannot extract text: {pdf_path} ({exc})") from exc
    finally:
        doc.close()


def detect_page_kinds(path: str | Path) -> list[PageKind]:
    """Classify pages using text length, image coverage and visibility."""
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
    """Classify a whole PDF."""
    kinds = detect_page_kinds(path)

    if all(kind == "text" for kind in kinds):
        return "pdf-text"

    if all(kind == "scan" for kind in kinds):
        return "pdf-scan"

    return "mixed"


def convert_pdf(path: str | Path) -> str:
    """Extract text from a text PDF with page markers.

    Raises ScannedPdfError if one or more pages need OCR.
    """
    pdf_path, texts = read_pages(path)
    kinds = detect_page_kinds(pdf_path)

    scan_pages = [number for number, kind in enumerate(kinds, start=1) if kind == "scan"]

    if scan_pages:
        logger.warning("%s: scan pages %s", pdf_path, scan_pages)

        raise ScannedPdfError(
            pdf_path,
            scan_pages,
            len(texts),
        )

    blocks: list[str] = []

    for number, text in enumerate(texts, start=1):
        if not text.endswith("\n"):
            text += "\n"

        blocks.append(PAGE_MARKER_TEMPLATE.format(n=number) + "\n" + text)

    logger.info(
        "%s: converted %d pages",
        pdf_path,
        len(texts),
    )

    return "".join(blocks)


def split_pages(text: str) -> dict[int, str]:
    """Parse page markers back into a dictionary."""
    matches = list(PAGE_MARKER_RE.finditer(text))
    pages: dict[int, str] = {}

    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)

        pages[int(match.group(1))] = text[match.end() : end]

    return pages


def extract_tables(
    path: str | Path,
    page_number: int,
) -> list[list[list[str | None]]]:
    """Extract tables from one page using pdfplumber."""
    import pdfplumber

    pdf_path = _check_pdf_file(path)

    try:
        with pdfplumber.open(pdf_path) as pdf:
            if not 1 <= page_number <= len(pdf.pages):
                raise ValueError(f"page_number {page_number} out of range " f"1..{len(pdf.pages)}")

            return pdf.pages[page_number - 1].extract_tables()

    except ValueError:
        raise
    except Exception as exc:
        raise CorruptPdfError(f"Cannot read tables: {pdf_path} ({exc})") from exc
