# src/pharmeazor/convert/ocr_metrics.py
"""Character and digit error rates of OCR text against a verified reference.

The reference is a short excerpt of one page; the OCR text covers the whole page.
The excerpt is located by a semi-global alignment: the whole reference must be
matched, but the OCR text may start and end anywhere. Nobody picks the region
by hand.

Rules, fixed before any score is computed:
- Both texts are normalized the same way: Unicode NFC, then every run of
  whitespace (line breaks included) becomes one space. Case, accents and
  punctuation are kept. Line-end hyphens are not rejoined.
- [[PAGE n]] marker lines are removed from the OCR text.
- CER = edit distance(reference, window) / reference characters.
- DER = edit distance on the digits only / reference digits.
- A score is only printed when the matched window is 0.8 to 1.25 times as long
  as the reference. This is a length check only: it cannot prove that the
  window sits in the right place, so the matched text must still be read.
"""

import argparse
import logging
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from pharmeazor.convert.pdf import PAGE_MARKER_RE

logger = logging.getLogger(__name__)

UNKNOWN_MARK = "[?]"
_SPACES_RE = re.compile(r"\s+")
_DIGIT_RE = re.compile(r"[0-9]")


# Fixed before any score was computed, from the length of the reference alone.
MIN_LENGTH_RATIO = 0.8
MAX_LENGTH_RATIO = 1.25


@dataclass(frozen=True)
class Alignment:
    """Where the reference was found inside the OCR text."""

    start: int
    end: int
    window: str


@dataclass(frozen=True)
class OcrScore:
    """Error counts; the rates are derived from the counts."""

    reference_chars: int
    char_errors: int
    reference_digits: int
    digit_errors: int

    @property
    def cer(self) -> float:
        return self.char_errors / self.reference_chars

    @property
    def der(self) -> float:
        return self.digit_errors / self.reference_digits


def normalize(text: str) -> str:
    """NFC, then collapse every whitespace run to one space."""
    text = unicodedata.normalize("NFC", text)
    return _SPACES_RE.sub(" ", text).strip()


def load_reference(path: Path) -> str:
    """Read a reference file: skip '#' header lines and blank lines."""
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    kept = [line for line in lines if line.strip() and not line.startswith("#")]
    text = normalize(" ".join(kept))
    if not text:
        raise ValueError(f"{path}: the reference is empty")
    if UNKNOWN_MARK in text:
        raise ValueError(
            f"{path}: contains {UNKNOWN_MARK} markers; " "excluding them is not implemented"
        )
    return text


def load_ocr_text(path: Path) -> str:
    """Read OCR text, drop [[PAGE n]] marker lines, then normalize."""
    raw = path.read_text(encoding="utf-8-sig")
    return normalize(PAGE_MARKER_RE.sub("", raw))


def levenshtein(a: str, b: str) -> int:
    """Edit distance (insertions, deletions, substitutions cost 1 each)."""
    if len(a) < len(b):
        a, b = b, a
    previous = list(range(len(b) + 1))
    for i, char_a in enumerate(a, start=1):
        current = [i]
        for j, char_b in enumerate(b, start=1):
            current.append(
                min(
                    previous[j] + 1,
                    current[j - 1] + 1,
                    previous[j - 1] + (char_a != char_b),
                )
            )
        previous = current
    return previous[-1]


def locate_excerpt(reference: str, ocr_text: str) -> Alignment:
    """Find the stretch of ocr_text closest to the whole reference."""
    n = len(ocr_text)
    previous_cost = [0] * (n + 1)  # the OCR text may start anywhere for free
    previous_start = list(range(n + 1))
    for i, ref_char in enumerate(reference, start=1):
        current_cost = [i]
        current_start = [0]
        for j in range(1, n + 1):
            diagonal = previous_cost[j - 1] + (ref_char != ocr_text[j - 1])
            missing = previous_cost[j] + 1  # reference char absent from the OCR
            extra = current_cost[j - 1] + 1  # additional char in the OCR
            best = min(diagonal, missing, extra)
            if best == diagonal:
                start = previous_start[j - 1]
            elif best == missing:
                start = previous_start[j]
            else:
                start = current_start[j - 1]
            current_cost.append(best)
            current_start.append(start)
        previous_cost, previous_start = current_cost, current_start
    end = min(range(n + 1), key=lambda j: (previous_cost[j], j))
    start = previous_start[end]
    return Alignment(start=start, end=end, window=ocr_text[start:end])


def check_alignment(reference: str, alignment: Alignment) -> str | None:
    """Return why the alignment cannot be trusted, or None if it passes.

    Only the window length is checked; it says nothing about whether the
    window sits in the right place.
    """
    if not reference:
        raise ValueError("the reference is empty")
    ratio = len(alignment.window) / len(reference)
    if MIN_LENGTH_RATIO <= ratio <= MAX_LENGTH_RATIO:
        return None
    return (
        f"the matched window has {len(alignment.window)} characters, "
        f"{ratio:.2f} times the reference length ({len(reference)}); "
        f"accepted range is {MIN_LENGTH_RATIO} to {MAX_LENGTH_RATIO}"
    )


def score_window(reference: str, window: str) -> OcrScore:
    """Count character and digit errors of window against reference."""
    if not reference:
        raise ValueError("the reference is empty")
    reference_digits = "".join(_DIGIT_RE.findall(reference))
    if not reference_digits:
        raise ValueError("the reference has no digits; digit error rate undefined")
    window_digits = "".join(_DIGIT_RE.findall(window))
    return OcrScore(
        reference_chars=len(reference),
        char_errors=levenshtein(reference, window),
        reference_digits=len(reference_digits),
        digit_errors=levenshtein(reference_digits, window_digits),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Locate a reference excerpt in OCR text; optionally score it."
    )
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--ocr", type=Path, required=True)
    parser.add_argument(
        "--score",
        action="store_true",
        help="also print the error counts (default: alignment only)",
    )
    args = parser.parse_args(argv)

    reference = load_reference(args.reference)
    ocr_text = load_ocr_text(args.ocr)
    alignment = locate_excerpt(reference, ocr_text)

    print(f"reference characters (normalized): {len(reference)}")
    print(f"OCR characters (normalized): {len(ocr_text)}")
    print(
        f"matched window: characters {alignment.start} to {alignment.end} "
        f"({alignment.end - alignment.start} characters)"
    )
    print("--- reference ---")
    print(reference)
    print("--- matched OCR window ---")
    print(alignment.window)

    problem = check_alignment(reference, alignment)
    if problem is None:
        print("alignment length check: passed")
    else:
        print(f"alignment length check: REJECTED, {problem}")

    if args.score:
        if problem is not None:
            print("no score computed: the alignment was rejected")
            return 2
        result = score_window(reference, alignment.window)
        print("--- scores ---")
        print(
            f"character errors: {result.char_errors} out of "
            f"{result.reference_chars} (CER {result.cer:.2%})"
        )
        print(
            f"digit errors: {result.digit_errors} out of "
            f"{result.reference_digits} (DER {result.der:.2%})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
