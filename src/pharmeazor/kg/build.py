"""Build the minimal knowledge graph: stage 1 (drugs) and stage 2 (documents).

Nothing here is a drug fact. Every edge is added with provenance through
GraphStore.add_edge. A document gets a node only if it is linked to exactly
one manifest row; otherwise it is skipped and the reason is reported.

Join rules (checked on the real files by diagnostics before this code):
- ANPP, Pharm'Net, DailyMed: the first 16 hex of the sha256 found in the
  manifest ``notes`` equals the lookup ``raw_sha256_prefix16``. DailyMed uses
  the VERIFIED manifest only; the full list (all HOLD) is never read.
- Ministry: exact ``drug`` and ``source_url`` (one manifest row each).
- ANSM: exact ``source_url``, and the sha256 of the ANSM CSV given to the
  builder must start with the lookup prefix.
"""

from __future__ import annotations

import csv
import hashlib
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pharmeazor.kg.store import GraphStore

logger = logging.getLogger(__name__)

HASH_RE = re.compile(r"sha256\s+([0-9a-fA-F]{64})", re.IGNORECASE)

# Positive list on purpose: HOLD manifests are never joined to documents.
HASH_MANIFESTS = {
    "anpp": "manifest_anpp.csv",
    "pharmnet": "manifest_pharmnet.csv",
    "dailymed": "manifest_dailymed_verified.csv",
}
MINISTRY_MANIFEST = "manifest_nomenclature.csv"
ANSM_MANIFEST = "manifest_ansm.csv"

PILOT_STATUS = {"yes": "confirmed", "to verify": "to_verify"}

ManifestHit = tuple[str, int, dict[str, str]]


def read_csv(path: Path) -> list[dict[str, str]]:
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


REQUIRED_PILOT_COLUMNS = ("dci_drug_list", "status_match", "role")


def load_pilot(path: Path) -> dict[str, str]:
    """Return {drug name: "confirmed" | "to_verify"} for rows with role "pilot".

    Reserve drugs are ignored. Any other status text raises, so a typo in
    configs/pilot_set.csv is never read as a confirmed match. A file without
    the required columns, or without any pilot row, raises instead of
    giving an empty graph.
    """
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in REQUIRED_PILOT_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"pilot file {Path(path).name} lacks columns: {missing}")
        rows = list(reader)
    pilot: dict[str, str] = {}
    for row in rows:
        if row.get("role") != "pilot":
            continue
        name = (row.get("dci_drug_list") or "").strip()
        status = (row.get("status_match") or "").strip()
        if not name or status not in PILOT_STATUS:
            raise ValueError(f"unexpected pilot row: {name!r} status {status!r}")
        pilot[name] = PILOT_STATUS[status]
    if not pilot:
        raise ValueError(f"pilot file {Path(path).name} has no row with role 'pilot'")
    return pilot


@dataclass(frozen=True)
class DocLink:
    doc_id: str
    manifest_file: str
    data_row: int  # 1-based data row (header excluded)
    manifest_row: dict[str, str]

    @property
    def row_ref(self) -> str:
        return f"{self.manifest_file} data_row={self.data_row}"


@dataclass
class BuildReport:
    drugs: int = 0
    documents: int = 0
    documents_edges: int = 0
    skipped: list[tuple[str, str]] = field(default_factory=list)  # (doc_id, reason)
    documents_without_drug_edge: list[str] = field(default_factory=list)


def index_manifest_hashes(manifests_dir: Path) -> dict[tuple[str, str], list[ManifestHit]]:
    index: dict[tuple[str, str], list[ManifestHit]] = {}
    for source, filename in HASH_MANIFESTS.items():
        path = Path(manifests_dir) / filename
        if not path.exists():
            continue
        for number, row in enumerate(read_csv(path), start=1):
            hashes = {h.lower() for h in HASH_RE.findall(row.get("notes") or "")}
            if len(hashes) == 1:
                key = (source, next(iter(hashes))[:16])
                index.setdefault(key, []).append((filename, number, row))
    return index


def link_documents(
    lookup: list[dict[str, str]],
    manifests_dir: Path,
    ansm_csv: Path | None,
    skip_doc_ids: frozenset[str] = frozenset(),
) -> tuple[list[DocLink], list[tuple[str, str]]]:
    """Link each lookup row to exactly one manifest row, or report why not."""
    manifests_dir = Path(manifests_dir)
    hash_index = index_manifest_hashes(manifests_dir)
    ministry = (
        read_csv(manifests_dir / MINISTRY_MANIFEST)
        if (manifests_dir / MINISTRY_MANIFEST).exists()
        else []
    )
    ansm_rows = (
        read_csv(manifests_dir / ANSM_MANIFEST) if (manifests_dir / ANSM_MANIFEST).exists() else []
    )
    ansm_prefix = hashlib.sha256(Path(ansm_csv).read_bytes()).hexdigest()[:16] if ansm_csv else None

    links: list[DocLink] = []
    skipped: list[tuple[str, str]] = []
    for row in lookup:
        doc_id, source = row["doc_id"], row["source_name"]
        if doc_id in skip_doc_ids:
            skipped.append((doc_id, "excluded by --skip-doc-id"))
            continue
        hits: list[ManifestHit]
        if source in HASH_MANIFESTS:
            hits = hash_index.get((source, row["raw_sha256_prefix16"].lower()), [])
        elif source == "ministry":
            hits = [
                (MINISTRY_MANIFEST, n, r)
                for n, r in enumerate(ministry, start=1)
                if r.get("drug") == row["drug_name"] and r.get("source_url") == row["source_url"]
            ]
        elif source == "ansm":
            if ansm_prefix is None:
                skipped.append((doc_id, "no ANSM CSV given"))
                continue
            if ansm_prefix != row["raw_sha256_prefix16"].lower():
                skipped.append((doc_id, "ANSM CSV hash does not match the lookup"))
                continue
            hits = [
                (ANSM_MANIFEST, n, r)
                for n, r in enumerate(ansm_rows, start=1)
                if r.get("source_url") == row["source_url"]
            ]
        else:
            skipped.append((doc_id, f"unknown source {source!r}"))
            continue
        if len(hits) != 1:
            skipped.append((doc_id, f"{len(hits)} manifest rows matched, expected 1"))
            continue
        filename, number, manifest_row = hits[0]
        links.append(DocLink(doc_id, filename, number, manifest_row))
    return links, skipped


def build_graph(
    store: GraphStore,
    pilot: dict[str, str],
    lookup: list[dict[str, str]],
    manifests_dir: Path,
    ansm_csv: Path | None = None,
    skip_doc_ids: frozenset[str] = frozenset(),
) -> BuildReport:
    """Stages 1 and 2: Drug nodes, Document nodes, DOCUMENTS edges."""
    report = BuildReport()
    for name, status in pilot.items():
        store.add_node(f"drug:{name}", "Drug", name=name, pilot_status=status)
        report.drugs += 1

    links, report.skipped = link_documents(lookup, manifests_dir, ansm_csv, skip_doc_ids)
    by_doc_id = {row["doc_id"]: row for row in lookup}
    for link in links:
        row = by_doc_id[link.doc_id]
        attrs: dict[str, Any] = {
            "source_name": row["source_name"],
            "authority_level": int(row["authority_level"]),
            "collected_at": row["collected_at"],
            "source_url": row["source_url"],
            "language": row["language"],
            "format": row["format"],
        }
        version = (link.manifest_row.get("source_version") or "").strip()
        if version:
            attrs["source_version"] = version
        store.add_node(link.doc_id, "Document", **attrs)
        report.documents += 1

        drug_name = row["drug_name"]
        if drug_name in pilot:
            edge_attrs = {"pilot_status": "to_verify"} if pilot[drug_name] == "to_verify" else {}
            store.add_edge(
                link.doc_id,
                "DOCUMENTS",
                f"drug:{drug_name}",
                {"doc_id": link.doc_id, "row_ref": link.row_ref},
                **edge_attrs,
            )
            report.documents_edges += 1
        else:
            report.documents_without_drug_edge.append(link.doc_id)
    return report
