# src/pharmeazor/convert/ocr.py
"""OCR for scanned PDFs, producing the same text format as convert_pdf.

Output format (identical to pdf.convert_pdf, so split_pages works on both):

    [[PAGE 1]]
    text of page 1
    [[PAGE 2]]
    text of page 2

Pages are processed one at a time: a page is rendered to a grayscale image
at OCR_DPI, passed to Tesseract, then released. Memory stays flat on large
files.

What this module does NOT do (by design):
- No cleaning, spell-correction, or digit/unit repair. OCR can confuse
  0/O, 1/l, 5/S. We never fix them silently. Instead we record a mean
  confidence per page (see PageReport) and log a warning when it is low.
  Cleaning belongs to clean.py.
- No handling of right-to-left text. Tesseract returns Arabic in logical
  order. We never reverse, reorder, or normalize it.
  
Arabic status: UNVERIFIED. The Arabic test in tests/test_ocr.py is skipped
unless PHARMEAZOR_ARABIC_FONT and the 'ara' language pack are available, so
no automatic result exists. Do not assume Arabic output is correct (letters,
Arabic-Indic digits, word order) until the manual check recorded in
docs/ocr_arabic_status.md has been done. Never use Arabic OCR text as a
drug fact without a human check.

Tesseract is found at call time, not at import time, so this module can be
imported on a machine without Tesseract.
"""

from __future__ import annotations

import logging
import os
import shutil
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import pymupdf
import pytesseract
from dotenv import load_dotenv
from PIL import Image

from pharmeazor.convert.pdf import (
    PAGE_MARKER_TEMPLATE,
    CorruptPdfError,
    PdfError,
    detect_page_kinds,
    read_pages,
)

logger = logging.getLogger(__name__)

# Rendering resolution. 300 dpi is the usual OCR sweet spot: below ~200 dpi
# small digits become unreliable; above 300 the gain is small while time and
# memory grow quickly (A4 at 300 dpi is about 2480x3508 px).
OCR_DPI = 300

# fra + ara: the project's documents are French and/or Arabic. The first
# language is the primary one. Pass ["eng"] for English scans.
DEFAULT_LANGS: tuple[str, ...] = ("fra", "ara")

# Mean Tesseract confidence (0-100) under which a page is flagged.
# PROVISIONAL: tune on real scans.
LOW_CONFIDENCE_THRESHOLD = 60.0

TESSERACT_CMD_ENV = "TESSERACT_CMD"

PageMethod = Literal["ocr", "embedded"]


class OcrError(PdfError):
    """Base class for OCR problems (a PdfError, so one except catches all)."""


class TesseractNotFoundError(OcrError):
    """The Tesseract executable cannot be found or run."""


class MissingLanguageError(OcrError):
    """A requested language pack is not installed in Tesseract."""

    def __init__(self, missing: list[str], available: list[str]) -> None:
        self.missing = missing
        self.available = available
        super().__init__(
            f"Tesseract language pack(s) not installed: {', '.join(missing)}. "
            "Install them (Windows installer: 'Additional language data', or "
            "copy the .traineddata file into the tessdata folder), then check "
            "with: tesseract --list-langs"
        )


class OcrFailedError(OcrError):
    """OCR failed on one page. The page number is always given."""

    def __init__(self, page: int, reason: str) -> None:
        self.page = page
        self.reason = reason
        super().__init__(f"OCR failed on page {page}: {reason}")


@dataclass(frozen=True)
class PageReport:
    """Quality information about one page of the output.

    Attributes:
        page: 1-based physical page number.
        method: "ocr" or "embedded" (text layer kept as is).
        mean_confidence: mean Tesseract word confidence (0-100), or None for
            embedded pages and for OCR pages where no word was found.
        word_count: words counted (OCR: words with a valid confidence;
            embedded: whitespace-separated tokens).
        low_confidence: True when an OCR page is below the threshold or
            has no readable word.
    """

    page: int
    method: PageMethod
    mean_confidence: float | None
    word_count: int
    low_confidence: bool


def find_tesseract_cmd() -> str:
    """Locate the Tesseract executable.

    Order: TESSERACT_CMD (environment or .env), then PATH.

    Raises:
        TesseractNotFoundError: not found.
    """
    load_dotenv()  # does not override variables already set
    configured = os.environ.get(TESSERACT_CMD_ENV, "").strip()
    if configured:
        if not Path(configured).is_file():
            raise TesseractNotFoundError(
                f"{TESSERACT_CMD_ENV} points to a missing file: {configured}"
            )
        return configured
    found = shutil.which("tesseract")
    if found is None:
        raise TesseractNotFoundError(
            "Tesseract not found. Install it, then either add it to PATH or "
            f"set {TESSERACT_CMD_ENV} (in your .env or environment) to the "
            "full path of tesseract.exe."
        )
    return found


def _prepare_tesseract(langs: Sequence[str] | str) -> str:
    """Configure pytesseract, validate language codes, return 'fra+ara'."""
    pytesseract.pytesseract.tesseract_cmd = find_tesseract_cmd()
    codes = [langs] if isinstance(langs, str) else list(langs)
    codes = [c.strip() for part in codes for c in part.split("+") if c.strip()]
    if not codes:
        raise ValueError("langs must contain at least one language code")
    try:
        available = list(pytesseract.get_languages(config=""))
    except pytesseract.TesseractNotFoundError as exc:
        raise TesseractNotFoundError(f"Tesseract cannot be run: {exc}") from exc
    except Exception as exc:
        raise OcrError(f"Cannot list Tesseract languages: {exc}") from exc
    missing = [code for code in codes if code not in available]
    if missing:
        raise MissingLanguageError(missing, available)
    return "+".join(codes)


def _with_final_newline(text: str) -> str:
    """Same rule as convert_pdf: end with a newline so markers start a line."""
    return text if text.endswith("\n") else text + "\n"


def _mean_confidence(data: dict[str, list]) -> tuple[float | None, int]:
    """Mean confidence over real words. Tesseract uses -1 for non-words."""
    confs = [
        float(conf)
        for conf, word in zip(data["conf"], data["text"], strict=True)
        if float(conf) >= 0 and str(word).strip()
    ]
    if not confs:
        return None, 0
    return sum(confs) / len(confs), len(confs)


def _ocr_page(doc: pymupdf.Document, number: int, lang: str) -> tuple[str, PageReport]:
    """Render one page and run Tesseract on it. number is 1-based."""
    try:
        page = doc[number - 1]
        pix = page.get_pixmap(dpi=OCR_DPI, colorspace=pymupdf.csGRAY, alpha=False)
        image = Image.frombytes("L", (pix.width, pix.height), pix.samples)
        text = pytesseract.image_to_string(image, lang=lang)
        data = pytesseract.image_to_data(image, lang=lang, output_type=pytesseract.Output.DICT)
    except pytesseract.TesseractNotFoundError as exc:
        raise TesseractNotFoundError(f"Tesseract cannot be run: {exc}") from exc
    except Exception as exc:
        raise OcrFailedError(number, f"{type(exc).__name__}: {exc}") from exc
    finally:
        # Release the big objects before the next page (flat memory use).
        image = pix = None  # noqa: F841

    mean, words = _mean_confidence(data)
    low = mean is None or mean < LOW_CONFIDENCE_THRESHOLD
    if mean is None:
        logger.warning("page %d: OCR found no readable word", number)
    elif low:
        logger.warning(
            "page %d: low OCR confidence %.1f (threshold %.0f)",
            number,
            mean,
            LOW_CONFIDENCE_THRESHOLD,
        )
    return text, PageReport(number, "ocr", mean, words, low)


def _validate_pages(pages: Iterable[int], total: int) -> set[int]:
    wanted = set(pages)
    bad = sorted(n for n in wanted if not 1 <= n <= total)
    if bad:
        raise ValueError(f"page numbers out of range 1..{total}: {bad}")
    return wanted


def ocr_pdf_with_report(
    path: str | Path,
    langs: Sequence[str] = DEFAULT_LANGS,
    *,
    pages: Iterable[int] | None = None,
) -> tuple[str, list[PageReport]]:
    """OCR the scan pages of a PDF and return (text, one PageReport per page).

    By default only pages that detect_page_kinds classifies as "scan" are
    OCR'd. Text pages keep their embedded text, exactly as convert_pdf would
    give it, so a "mixed" PDF is handled in one call.

    Args:
        path: the PDF file.
        langs: Tesseract language codes, e.g. ["fra", "ara"].
        pages: optional 1-based page numbers to OCR even if they have a text
            layer (added to the scan pages).

    Raises:
        PdfNotFoundError, NotAPdfError, EncryptedPdfError, CorruptPdfError,
        EmptyPdfError: the file cannot be used (same as pdf.py).
        TesseractNotFoundError, MissingLanguageError: OCR is not available.
        OcrFailedError: one page failed (the page number is in the error).
        ValueError: bad `langs` or `pages`.
    """
    pdf_path, embedded = read_pages(path)
    kinds = detect_page_kinds(pdf_path)
    total = len(embedded)

    to_ocr = {n for n, kind in enumerate(kinds, start=1) if kind == "scan"}
    if pages is not None:
        to_ocr |= _validate_pages(pages, total)

    reports: dict[int, PageReport] = {}
    texts: dict[int, str] = {}

    if to_ocr:
        lang = _prepare_tesseract(langs)
        try:
            doc = pymupdf.open(str(pdf_path))
        except Exception as exc:
            raise CorruptPdfError(f"Cannot read PDF: {pdf_path} ({exc})") from exc
        try:
            for number in sorted(to_ocr):
                texts[number], reports[number] = _ocr_page(doc, number, lang)
        finally:
            doc.close()

    blocks: list[str] = []
    for number in range(1, total + 1):
        if number not in texts:
            text = embedded[number - 1]
            texts[number] = text
            reports[number] = PageReport(number, "embedded", None, len(text.split()), False)
        blocks.append(
            PAGE_MARKER_TEMPLATE.format(n=number) + "\n" + _with_final_newline(texts[number])
        )

    logger.info("%s: %d pages, %d OCR'd", pdf_path, total, len(to_ocr))
    return "".join(blocks), [reports[n] for n in range(1, total + 1)]


def ocr_pdf(
    path: str | Path,
    langs: Sequence[str] = DEFAULT_LANGS,
    *,
    pages: Iterable[int] | None = None,
) -> str:
    """Part 10 interface: OCR a PDF and return text with page markers.

    Thin wrapper around ocr_pdf_with_report that drops the quality report.
    """
    text, _ = ocr_pdf_with_report(path, langs, pages=pages)
    return text
