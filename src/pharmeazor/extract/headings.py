"""Heading normalisation for RCP section splitting.

The normalised form is used ONLY for matching heading lines. Section text is
always cut from the original string, so the original wording is never altered.
"""

from __future__ import annotations

import re
import unicodedata

# A heading line such as "4.2. Posologie ..." or "4.2 Posologie ...".
# Only "N.N" numbers are recognised (e.g. 4.1, 4.2, 5.1).
_NUMBERED_RE = re.compile(r"^\s*(\d{1,2}\.\d{1,2})\.?\s+(\S.*?)\s*$")

_APOSTROPHES = str.maketrans(
    {
        "\u2019": "'",
        "\u2018": "'",
        "\u02bc": "'",
        "\u00b4": "'",
        "`": "'",
    }
)


def normalize_title(text: str) -> str:
    """Return a comparison form of a heading title.

    Lowercases, removes accents, unifies apostrophes, collapses whitespace
    (including non-breaking spaces) and drops a trailing colon.
    """
    text = text.translate(_APOSTROPHES)
    decomposed = unicodedata.normalize("NFKD", text)
    without_accents = "".join(char for char in decomposed if not unicodedata.combining(char))
    collapsed = " ".join(without_accents.casefold().split())
    return collapsed.rstrip(" :")


def parse_heading_line(line: str) -> tuple[str | None, str]:
    """Split a line into (section number or None, normalised title).

    This function only parses. The caller must check that the number and the
    title form an expected pair, because a body line such as "2.5 mg ..."
    also parses as a numbered line.
    """
    match = _NUMBERED_RE.match(line)
    if match:
        return match.group(1), normalize_title(match.group(2))
    return None, normalize_title(line)
