# src/pharmeazor/collect/base.py
"""Collector contract (documentation only).

Every collector module (dzair_pharma.py, medalgerie.py, anpp.py, ...) exposes:

    def collect(drug: str) -> list[tuple[bytes, DocumentRecord]]

Rules:
- Collectors NEVER write to the database or to data/ directly.
- Collectors leave `doc_id` empty; the storage layer fills it.
- Only call a live site if the source audit decision is "automated".
"""

from typing import Protocol

from pharmeazor.store.models import DocumentRecord

CollectResult = list[tuple[bytes, DocumentRecord]]


class Collector(Protocol):
    def collect(self, drug: str) -> CollectResult:
        """Return (raw_bytes, provenance) for each document found for this drug."""
        ...
