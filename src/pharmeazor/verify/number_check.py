"""Deterministic number checker (fails closed).

Every number in an answer (dose, duration, threshold, frequency, percentage)
must appear in at least one cited passage after normalization. The checker
never judges whether a number is medically plausible: it only checks that the
same value, with the same unit, is present in the cited text.

Matching is strict on purpose: "1 g" does not match "1000 mg", and a range
("500 mg à 1 g") must appear as a range in a passage, not as two loose numbers.
Anything unclear returns ok=False.
Limits: the checker does not check what a number refers to (a dose can be
attached to the wrong drug or population). A bare number in the answer (no
unit) matches the same value with any unit in a passage; a number with a unit
never matches a bare number or another unit.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

logger = logging.getLogger(__name__)

# (value as canonical string, canonical unit or None)
Quantity = tuple[str, str | None]

_SPACES = re.compile("[\u00a0\u202f\u2009\u2007\u200a]")
_LIST_NUMBERING = re.compile(r"(?m)^\s*\d+[.)]\s+")
_CITATION_MARKER = re.compile(r"\[\d+\]")
_WHITESPACE = re.compile(r"\s+")

_NUM = r"\d{1,3}(?: \d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?"
_BASE = (
    r"(?:microgrammes?|milligrammes?|grammes?|µg|mcg|mg|kg|g|ml|l|%|"
    r"heures?|h|jours?|j|semaines?|mois|ans?)"
)
_UNIT = (
    r"mg/kg/j(?:ours?)?|mg/kg|mg/j(?:ours?)?|g/j(?:ours?)?|ml/kg|"
    rf"{_BASE}\s*/\s*(?:\d+(?:[.,]\d+)?\s*)?[A-Za-zÀ-ÿ]+|"
    r"fois\s+par\s+jour|fois\s*/\s*jour|fois|"
    r"microgrammes?|milligrammes?|grammes?|µg|mcg|mg|kg|g|ml|l|%|"
    r"heures?|h|jours?|j|semaines?|mois|ans?"
)
_TOKEN = re.compile(
    rf"(?<![A-Za-zÀ-ÿ0-9_.,/])"
    rf"(?:(?P<frac>\d+/\d+)|(?P<num>{_NUM})(?:\s*(?P<unit>{_UNIT})(?![A-Za-zÀ-ÿ]))?)"
)
_RANGE_SEP = re.compile(r"^\s*(?:à|-|–|—)\s*$")

_THOUSANDS_LOOKALIKE = re.compile(r"^[1-9]\d{0,2}(?:[.,]\d{3})+$")


class SpelledNumberError(ValueError):
    """A spelled number next to a unit/range that we cannot convert safely."""


_WORDS = {
    "zéro": 0,
    "zero": 0,
    "un": 1,
    "une": 1,
    "deux": 2,
    "trois": 3,
    "quatre": 4,
    "cinq": 5,
    "six": 6,
    "sept": 7,
    "huit": 8,
    "neuf": 9,
    "dix": 10,
    "onze": 11,
    "douze": 12,
    "treize": 13,
    "quatorze": 14,
    "quinze": 15,
    "seize": 16,
    "vingt": 20,
    "vingts": 20,
    "trente": 30,
    "quarante": 40,
    "cinquante": 50,
    "soixante": 60,
    "cent": 100,
    "cents": 100,
    "mille": 1000,
}
# Recognised but not supported: block (fail closed) when next to a unit/range.
_UNMAPPED = {
    "septante",
    "huitante",
    "nonante",
    "million",
    "millions",
    "milliard",
    "milliards",
    "millier",
    "milliers",
}
_ALL_WORDS = set(_WORDS) | _UNMAPPED
_W = "(?:" + "|".join(sorted(_ALL_WORDS, key=len, reverse=True)) + ")"
_L = r"A-Za-zÀ-ÿ"

_HYPHEN = re.compile(rf"(?<![\w-])[{_L}]+(?:-[{_L}]+)+(?![\w-])")
_PHRASE = re.compile(rf"(?<![\w-])({_W}(?:(?:-|\s+et\s+|\s+){_W})*)(?![\w-])", re.IGNORECASE)
_NEAR_UNIT = re.compile(
    rf"\s*(?:{_UNIT}|comprim[ée]s?|g[ée]lules?|gouttes?|ampoules?|sachets?|"
    rf"doses?|minutes?|min)(?![{_L}])",
    re.IGNORECASE,
)
_RANGE_AFTER = re.compile(
    rf"(?:\s*(?:à|-|–|—)\s*|\s+(?:a|to)\s+)(?:\d|{_W}(?![{_L}]))", re.IGNORECASE
)
_RANGE_BEFORE = re.compile(rf"(?:\d|{_W})(?:\s*(?:à|-|–|—)\s*|\s+(?:a|to)\s+)$", re.IGNORECASE)


def _parse_words(tokens: list[str]) -> int | None:
    """French number words -> int, or None if the sequence is invalid."""
    total = cur = 0
    prev: int | None = None
    for t in tokens:
        if t == "et":
            continue
        if t in _UNMAPPED or t not in _WORDS:
            return None
        v = _WORDS[t]
        if v == 100:
            cur = (cur or 1) * 100
            prev = v
        elif v == 1000:
            total += (cur or 1) * 1000
            cur, prev = 0, v
        else:
            if t in ("vingt", "vingts") and prev == 4 and cur % 100 == 4:
                cur += 76  # quatre-vingt = 80
                prev = 20
                continue
            if prev is not None and prev not in (100, 1000) and v >= prev:
                return None  # vingt-vingt, deux-trois ...
            cur += v
            prev = v
    return total + cur


def _spelled_to_digits(text: str) -> str:
    # 1) hyphenated compounds FIRST, so "vingt-quatre" never becomes "20-4"
    def hyphen(m: re.Match) -> str:
        parts = m.group(0).lower().split("-")
        if not any(p in _ALL_WORDS for p in parts):
            return m.group(0)  # "peut-être", "mg-kg"...
        value = _parse_words(parts)
        if value is None:
            raise SpelledNumberError(m.group(0))
        return str(value)

    text = _HYPHEN.sub(hyphen, text)

    # 2) spelled numbers next to a unit or in a range
    def phrase(m: re.Match) -> str:
        before, after = m.string[: m.start()], m.string[m.end() :]
        if not (
            _NEAR_UNIT.match(after) or _RANGE_AFTER.match(after) or _RANGE_BEFORE.search(before)
        ):
            return m.group(0)  # "les deux medicaments": ignored
        value = _parse_words(re.split(r"[\s-]+", m.group(1).lower()))
        if value is None:
            raise SpelledNumberError(m.group(1))
        return str(value)

    return _PHRASE.sub(phrase, text)


_UNIT_WORDS = {
    "j": "jour",
    "jour": "jour",
    "jours": "jour",
    "h": "h",
    "heure": "h",
    "heures": "h",
    "mcg": "µg",
    "microgramme": "µg",
    "microgrammes": "µg",
    "milligramme": "mg",
    "milligrammes": "mg",
    "gramme": "g",
    "grammes": "g",
    "semaine": "semaine",
    "semaines": "semaine",
    "an": "an",
    "ans": "an",
}


@dataclass(frozen=True)
class CheckResult:
    ok: bool
    unsupported: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class _Item:
    raw: str
    first: Quantity
    second: Quantity | None = None  # set when the item is a range
    loose_ok: bool = False  # bare number with no letters after it


_PERCENT_WORDS = re.compile(
    rf"(?<![{_L}])(?P<n>\d+(?:[.,]\d+)?|{_W})\s*(?:pour[\s-]?cent|pourcent)(?![{_L}])",
    re.IGNORECASE,
)


def _normalize_text(text: str) -> str:
    text = _SPACES.sub(" ", text)
    text = text.replace("μ", "µ")
    text = _PERCENT_WORDS.sub(r"\g<n> %", text)
    text = _spelled_to_digits(text)
    return text


def _squash(text: str) -> str:
    return _WHITESPACE.sub(" ", text).strip().lower()


def _canon_unit(unit: str | None) -> str | None:
    if unit is None:
        return None
    compact = re.sub(r"\s+", "", unit.lower())
    if compact in {"foisparjour", "fois/jour"}:
        return "fois/jour"
    parts = [_UNIT_WORDS.get(p, p) for p in compact.split("/")]
    return "/".join(parts)


def _canon_value(raw: str) -> str:
    compact = raw.replace(" ", "")
    if _THOUSANDS_LOOKALIKE.match(compact):
        return "amb:" + compact  # 1.000 may mean 1 or 1000: never equals another value
    cleaned = compact.replace(",", ".")
    try:
        value = Decimal(cleaned)
    except InvalidOperation as exc:  # fail closed: caller catches
        raise ValueError(f"cannot parse number: {raw!r}") from exc
    return format(value.normalize(), "f")


def _extract(text: str) -> list[_Item]:
    """Return quantities and ranges found in already-normalized text."""
    matches = list(_TOKEN.finditer(text))
    items: list[_Item] = []
    i = 0
    while i < len(matches):
        m = matches[i]
        if m.group("frac"):
            frac = m.group("frac")
            items.append(_Item(frac, (frac, "frac")))
            i += 1
            continue
        q1: Quantity = (_canon_value(m.group("num")), _canon_unit(m.group("unit")))
        nxt = matches[i + 1] if i + 1 < len(matches) else None
        if (
            nxt is not None
            and not nxt.group("frac")
            and _RANGE_SEP.match(text[m.end() : nxt.start()])
        ):
            q2: Quantity = (_canon_value(nxt.group("num")), _canon_unit(nxt.group("unit")))
            if q1[1] is None:
                q1 = (q1[0], q2[1])
            raw = text[m.start() : nxt.end()]
            items.append(_Item(raw, q1, q2))
            i += 2
            continue
        tail = text[m.end() :]
        loose = m.group("unit") is None and not re.match(r"\s*[A-Za-zÀ-ÿµ%]", tail)
        items.append(_Item(text[m.start() : m.end()], q1, None, loose))
        i += 1
    return items


def _passage_index(
    passages: list[str],
) -> tuple[set[Quantity], set[str], set[tuple[Quantity, Quantity]]]:
    quantities: set[Quantity] = set()
    values: set[str] = set()
    ranges: set[tuple[Quantity, Quantity]] = set()
    for passage in passages:
        for item in _extract(_squash(_normalize_text(passage))):
            quantities.add(item.first)
            values.add(item.first[0])
            if item.second is not None:
                quantities.add(item.second)
                values.add(item.second[0])
                ranges.add((item.first, item.second))
    return quantities, values, ranges


def check_numbers(answer: str, passages: list[str]) -> CheckResult:
    """Check that every number of ``answer`` appears in ``passages``.

    Returns CheckResult(ok, unsupported). Fails closed: any parsing problem,
    wrong input type, or number found without a supporting passage gives
    ok=False.
    """
    try:
        if not isinstance(answer, str) or not isinstance(passages, list):
            raise TypeError("answer must be str and passages a list of str")
        if not all(isinstance(p, str) for p in passages):
            raise TypeError("every passage must be a str")

        cleaned = _normalize_text(answer)
        cleaned = _LIST_NUMBERING.sub("", cleaned)
        cleaned = _CITATION_MARKER.sub(" ", cleaned)
        items = _extract(_squash(cleaned))
        if not items:
            return CheckResult(ok=True, unsupported=[])

        quantities, values, ranges = _passage_index(passages)
        unsupported: list[str] = []
        for item in items:
            if item.second is not None:
                found = (item.first, item.second) in ranges
            else:
                found = item.first in quantities or (item.loose_ok and item.first[0] in values)
            if not found:
                unsupported.append(item.raw)
        return CheckResult(ok=not unsupported, unsupported=unsupported)
    except SpelledNumberError as exc:
        logger.warning("unconvertible spelled number: %s", exc)
        return CheckResult(ok=False, unsupported=[str(exc)])
    except Exception as exc:  # noqa: BLE001 - fail closed on anything unexpected
        logger.warning("number check failed closed: %s", exc)
        return CheckResult(ok=False, unsupported=["<unparseable input>"])
