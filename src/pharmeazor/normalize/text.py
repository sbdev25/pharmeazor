"""Text normalization for drug names (original wording is kept elsewhere)."""

import re
import unicodedata


def normalize(text: str | None) -> str:
    """Return the comparison form of a drug name.

    Upper case, accents removed, only A-Z, 0-9, "+" and "/" kept (every other
    character becomes a space), spaces collapsed. Digits, '+' and '/' are kept
    on purpose: they separate strengths and combinations. None or empty gives ''.
    Names only, never passages or numbers.
    """
    t = unicodedata.normalize("NFKD", text or "")
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.upper()
    t = re.sub(r"[^A-Z0-9+/ ]", " ", t)
    return re.sub(r"\s+", " ", t).strip()
