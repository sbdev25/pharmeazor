# src/pharmeazor/convert/clean.py
"""Conservative text cleaning for converted documents (part 4a).

Works on text produced by convert_pdf / ocr_pdf ("[[PAGE n]]" markers)
and also on plain text (web text).

Pure functions on str: no file IO, no network, no LLM, no OCR.

    clean_text(text, options=None) -> str
    clean_text_with_report(text, options=None) -> (str, CleanReport)

THE RULE: whitespace and invisible characters only. Never paraphrase,
never spell-correct, never intentionally change a digit, unit or dosage.

A guard raises CleanInvariantError if the sequence of digit tokens or
page-marker numbers changes.

Properties:
- deterministic
- idempotent
- every marker line is copied unchanged
- page numbers never move

Defaults:
  a  line endings -> "\\n"
  b  strip trailing spaces/tabs; collapse 3+ blank lines to 2;
     each page ends with exactly one "\\n"
  c  remove U+00AD, U+200B, U+2060, U+FEFF (never between digits)
     Arabic shaping and direction controls are preserved
  d  U+00A0 and U+202F -> normal space
  f  ligatures U+FB00-U+FB04 -> ff, fi, fl, ffi, ffl

Not done:
- dehyphenation (4b)
- rejoining wrapped lines
- header/footer removal
- OCR noise removal
- Arabic normalization or reordering
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from dataclasses import dataclass, fields

from pharmeazor.convert.pdf import PAGE_MARKER_RE

logger = logging.getLogger(__name__)

# Change this when a default cleaning rule changes.
CLEAN_VERSION = "1"

# Safe invisible characters to remove.
_REMOVABLE_INVISIBLE = "\u00ad\u200b\u2060\ufeff"
_INVISIBLE_RUN_RE = re.compile(f"[{_REMOVABLE_INVISIBLE}]+")

# Never touched: shaping and direction controls.
_PROTECTED_CONTROLS = frozenset(
    "\u200c\u200d\u200e\u200f"
    + "".join(chr(code) for code in range(0x202A, 0x202F))
    + "".join(chr(code) for code in range(0x2066, 0x206A))
)

_NBSP_CHARS = ("\u00a0", "\u202f")

_LIGATURES = {
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
}
_LIGATURE_TABLE = {ord(char): repl for char, repl in _LIGATURES.items()}

# Four or more consecutive newlines = three or more blank lines.
_BLANK_RUN_RE = re.compile(r"\n{4,}")

# \d matches Unicode decimal digits, including Arabic-Indic digits.
_DIGITS_RE = re.compile(r"\d+")


class CleanError(Exception):
    """Base class for errors raised by this module."""


class CleanInvariantError(CleanError):
    """Cleaning changed a digit token or a page-marker number."""

    pass


@dataclass(frozen=True)
class CleanOptions:
    """One switch per cleaning operation."""

    normalize_newlines: bool = True
    strip_trailing_whitespace: bool = True
    collapse_blank_lines: bool = True
    remove_invisible: bool = True
    normalize_spaces: bool = True
    map_ligatures: bool = True
    check_invariants: bool = True


@dataclass(frozen=True)
class CleanReport:
    """Cleaning statistics only; no text or drug data."""

    version: str = CLEAN_VERSION
    pages: int = 0
    line_endings_converted: int = 0
    trailing_ws_lines: int = 0
    blank_lines_removed: int = 0
    invisible_removed: int = 0
    invisible_kept_between_digits: int = 0
    protected_controls_kept: int = 0
    nbsp_replaced: int = 0
    ligatures_mapped: int = 0

    @property
    def total_changes(self) -> int:
        """Number of modifications (kept characters are not counted)."""
        return (
            self.line_endings_converted
            + self.trailing_ws_lines
            + self.blank_lines_removed
            + self.invisible_removed
            + self.nbsp_replaced
            + self.ligatures_mapped
        )


def _remove_invisible(text: str, counter: Counter[str]) -> str:
    """Remove safe invisible characters, except between two digits."""

    def replace(match: re.Match[str]) -> str:
        source = match.string
        before = source[match.start() - 1] if match.start() > 0 else ""
        after = source[match.end()] if match.end() < len(source) else ""

        if before.isdecimal() and after.isdecimal():
            counter["invisible_kept_between_digits"] += len(match.group(0))
            return match.group(0)

        counter["invisible_removed"] += len(match.group(0))
        return ""

    return _INVISIBLE_RUN_RE.sub(replace, text)


def _clean_block(
    text: str,
    options: CleanOptions,
    counter: Counter[str],
    *,
    is_page: bool,
) -> str:
    """Clean one page or the text outside page markers."""

    if options.remove_invisible:
        text = _remove_invisible(text, counter)

    counter["protected_controls_kept"] += sum(1 for char in text if char in _PROTECTED_CONTROLS)

    if options.normalize_spaces:
        for char in _NBSP_CHARS:
            counter["nbsp_replaced"] += text.count(char)
            text = text.replace(char, " ")

    if options.map_ligatures:
        counter["ligatures_mapped"] += sum(text.count(char) for char in _LIGATURES)
        text = text.translate(_LIGATURE_TABLE)

    if options.strip_trailing_whitespace:
        lines = text.split("\n")
        stripped = [line.rstrip(" \t") for line in lines]

        counter["trailing_ws_lines"] += sum(
            1 for old, new in zip(lines, stripped, strict=True) if old != new
        )
        text = "\n".join(stripped)

    if options.collapse_blank_lines:
        newlines_before = text.count("\n")
        text = _BLANK_RUN_RE.sub("\n\n\n", text)

        body = text.rstrip("\n")
        text = body + "\n" if (body or is_page) else ""

        counter["blank_lines_removed"] += max(0, newlines_before - text.count("\n"))

    elif (text or is_page) and not text.endswith("\n"):
        text += "\n"

    return text


def _digit_tokens(text: str) -> list[str]:
    """Return all consecutive digit sequences."""
    return _DIGITS_RE.findall(text)


def _marker_numbers(text: str) -> list[int]:
    """Return page-marker numbers."""
    return [int(number) for number in PAGE_MARKER_RE.findall(text)]


def _check_invariants(
    original: str,
    normalized: str,
    after: str,
) -> None:
    """Check that digits and page-marker numbers were preserved.

    Digits are compared with the true original.
    Markers are compared with the newline-normalized original because
    PAGE_MARKER_RE needs normalized line endings to match correctly.
    """

    if _digit_tokens(original) != _digit_tokens(after):
        raise CleanInvariantError("cleaning changed the sequence of digit tokens")

    if _marker_numbers(normalized) != _marker_numbers(after):
        raise CleanInvariantError("cleaning changed the page markers")


def clean_text_with_report(
    text: str,
    options: CleanOptions | None = None,
) -> tuple[str, CleanReport]:
    """Clean text and return (cleaned_text, report)."""

    opts = options or CleanOptions()
    original = text
    counter: Counter[str] = Counter()

    # Step 1: normalize line endings.
    if opts.normalize_newlines:
        counter["line_endings_converted"] += text.count("\r\n")
        text = text.replace("\r\n", "\n")

        counter["line_endings_converted"] += text.count("\r")
        text = text.replace("\r", "\n")

    # Keep a snapshot for page-marker comparison.
    # PAGE_MARKER_RE expects normalized line endings.
    normalized = text

    # Step 2: find page markers.
    matches = list(PAGE_MARKER_RE.finditer(text))

    # Step 3: clean text blocks while preserving markers.
    if not matches:
        cleaned = _clean_block(
            text,
            opts,
            counter,
            is_page=False,
        )
    else:
        parts = [
            _clean_block(
                text[: matches[0].start()],
                opts,
                counter,
                is_page=False,
            )
        ]

        for index, match in enumerate(matches):
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)

            # Copy the original marker instead of recreating it.
            marker_line = match.group(0).rstrip("\n")

            body = _clean_block(
                text[match.end() : end],
                opts,
                counter,
                is_page=True,
            )

            parts.append(marker_line + "\n" + body)

        cleaned = "".join(parts)

    # Step 4: check invariants.
    if opts.check_invariants:
        _check_invariants(original, normalized, cleaned)

    # Step 5: build the report.
    known = {field.name for field in fields(CleanReport)}

    report = CleanReport(
        pages=len(matches),
        **{key: value for key, value in counter.items() if key in known},
    )

    if report.total_changes:
        logger.info("cleaned text: %s", report)

    return cleaned, report


def clean_text(
    text: str,
    options: CleanOptions | None = None,
) -> str:
    """Clean text and return the cleaned result without the report."""

    cleaned, _ = clean_text_with_report(text, options)
    return cleaned
