"""Fake collector used to test the orchestrator and the replay guarantee.

It makes no network request and returns deterministic content, so running it
twice yields identical cleaned text (and therefore zero new documents).
Every source is MANUAL until the teacher answers; this is the only collector
that is registered for now.
"""

from __future__ import annotations

from datetime import UTC, datetime

from pharmeazor.store.models import DocumentRecord


def collect(drug: str) -> list[tuple[bytes, DocumentRecord]]:
    """Return one HTML and one table document for a placeholder drug name."""
    now = datetime.now(UTC)
    html = f"<html><body><h1>{drug}</h1><p>Fake leaflet text for {drug}.</p></body></html>"
    table = f"drug,field\n{drug},fake row\n"
    base = {
        "drug_name": drug,
        "source_name": "fake",
        "collected_at": now,
        "language": "en",
        "authority_level": 4,
        "robots_status": "manual",
        "license_notes": "Synthetic test data, not a real source.",
    }
    return [
        (
            html.encode("utf-8"),
            DocumentRecord(source_url=f"fake://{drug}/html", format="html", **base),
        ),
        (
            table.encode("utf-8"),
            DocumentRecord(source_url=f"fake://{drug}/table", format="table", **base),
        ),
    ]
