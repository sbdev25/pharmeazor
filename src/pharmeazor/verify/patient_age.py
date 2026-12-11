"""Let the answer repeat the patient's age stated in the question, and nothing else.

Only the wording "patient(e) (fictif) (age) de N ans" is removed before the number
check, and only when the question uses it with the same N. Age thresholds taken
from sources ("plus de N ans", "a partir de N ans") are still checked.
"""

from __future__ import annotations

import re

_AGE = re.compile(
    r"\b(patiente?)(?:\s+fict(?:if|ive))?(?:\s+\u00e2g\u00e9e?)?\s+de\s+(\d{1,3})\s+ans\b",
    re.IGNORECASE,
)


def without_patient_age(answer: str, question: str) -> tuple[str, list[str]]:
    """Return the answer to check and the ages that were removed from it."""
    ages = {match.group(2) for match in _AGE.finditer(question)}
    removed: list[str] = []

    def drop(match: re.Match) -> str:
        if match.group(2) not in ages:
            return match.group(0)
        removed.append(match.group(2))
        return match.group(1)

    return _AGE.sub(drop, answer), removed
