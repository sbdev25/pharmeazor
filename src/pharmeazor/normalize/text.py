"""Text normalization for drug names (original wording is kept elsewhere)."""

import re
import unicodedata


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFKD", text or "")
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.upper()
    t = re.sub(r"[^A-Z0-9+/ ]", " ", t)
    return re.sub(r"\s+", " ", t).strip()
