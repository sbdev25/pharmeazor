"""Offline Pharm'Net collector: reads documents saved by hand and listed in a manifest.

No network access: Pharm'Net is a MANUAL source (docs/source_audit.md). The manifest uses the
template of docs/manifest_template.csv, read with the manifest reader of ingest_manual, so a
collected document gets exactly the provenance the manual-ingest CLI would give it.
"""

from __future__ import annotations

import unicodedata
from pathlib import Path

from pharmeazor.collect.base import CollectResult
from pharmeazor.ingest_manual import build_record, read_manifest

SOURCE = "pharmnet"
DEFAULT_MANIFEST = Path("data/manual/manifest_pharmnet.csv")


def _key(name: str) -> str:
    """Drug name without accents, case or edge spaces, so 'Paracétamol' finds 'paracetamol'."""
    name = unicodedata.normalize("NFKD", name)
    return "".join(c for c in name if not unicodedata.combining(c)).casefold().strip()


def collect(
    drug: str,
    manifest: str | Path = DEFAULT_MANIFEST,
    base_dir: str | Path = ".",
) -> CollectResult:
    """Return (raw_bytes, provenance) for every saved Pharm'Net document of this drug.

    An unknown drug gives an empty list. A missing manifest or a missing file raises
    FileNotFoundError, so the orchestrator counts it as a collection error.
    """
    manifest = Path(manifest)
    if not manifest.is_file():
        raise FileNotFoundError(f"manifest not found: {manifest}")
    wanted = _key(drug)
    results: CollectResult = []
    for row in read_manifest(manifest):
        if row["source"] != SOURCE or _key(row["drug"]) != wanted:
            continue
        path = Path(row["file_path"])
        if not path.is_absolute():
            path = Path(base_dir) / path
        if not path.is_file():
            raise FileNotFoundError(f"file not found: {path}")
        results.append((path.read_bytes(), build_record(row)))
    return results
