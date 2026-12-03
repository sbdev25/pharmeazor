"""ANSM stage: INTERACTS_WITH edges for the pairs that involve a pilot drug.

Nothing here is a drug fact. The level is copied as stored by the ANSM parser
and never filled, merged or reduced:
- ``level`` is empty when the printed level is composite (for example two
  codes joined by a dash) or missing; ``level_raw`` keeps what was printed.
- If the rows of one pair disagree, the edge gets ``level_conflict`` and no level.
Pairs are counted once (the source stores both directions). A name that is not
an exact pilot drug stays an InteractionPartner with the printed name; no class
membership is invented.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pharmeazor.kg.store import GraphStore
from pharmeazor.normalize.dictionary import classify_dci
from pharmeazor.normalize.text import normalize


@dataclass
class AnsmReport:
    rows_total: int = 0
    rows_outside_pilot: int = 0
    pairs: int = 0
    edges: int = 0
    partners: int = 0
    pairs_composite_level: int = 0
    pairs_missing_level: int = 0
    pairs_level_conflict: int = 0
    pairs_skipped: list[str] = field(default_factory=list)
    pilot_without_pair: list[str] = field(default_factory=list)
    skipped_reason: str = ""


def read_ansm_rows(path: Path) -> list[dict[str, str]]:
    """Read the ANSM CSV with the csv module (descriptions contain newlines)."""
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def classify_name(name_norm: str, pilot_norm: dict[str, str]) -> tuple[str | None, str]:
    """Return (pilot drug, "matched") for one exact match, else (None, status).

    status is "ambiguous" when the name only matches a pilot drug as a salt,
    a longer form or a combination, and "unmatched" otherwise.
    """
    exact: list[str] = []
    loose = False
    for original, norm in pilot_norm.items():
        kind = classify_dci(norm, name_norm)
        if kind == "exact":
            exact.append(original)
        elif kind in ("salt", "combo"):
            loose = True
    if len(exact) == 1:
        return exact[0], "matched"
    if exact or loose:
        return None, "ambiguous"
    return None, "unmatched"


def _printed(members: list[tuple[int, dict[str, str]]], name_norm: str) -> str:
    for _, row in members:
        for column in ("drug_a", "drug_b"):
            if normalize(row[column]) == name_norm:
                return row[column].strip()
    return name_norm


def add_ansm_edges(
    store: GraphStore,
    pilot: dict[str, str],
    rows: list[dict[str, str]],
    *,
    doc_id: str,
    csv_name: str,
    source_prefix: str,
) -> AnsmReport:
    """Add one INTERACTS_WITH edge per distinct pair that involves a pilot drug."""
    report = AnsmReport(rows_total=len(rows))
    if not store.has_node(doc_id):
        report.skipped_reason = f"Document node {doc_id!r} is not in the graph"
        return report

    pilot_norm = {name: normalize(name) for name in pilot}
    pairs: dict[frozenset[str], list[tuple[int, dict[str, str]]]] = defaultdict(list)
    for number, row in enumerate(rows, start=1):  # 1-based data row
        pairs[frozenset({normalize(row["drug_a"]), normalize(row["drug_b"])})].append((number, row))

    covered: set[str] = set()
    partner_ids: set[str] = set()
    for key, members in pairs.items():
        sides = {name: classify_name(name, pilot_norm) for name in sorted(key)}
        matched = [(name, side[0]) for name, side in sides.items() if side[1] == "matched"]
        if not matched:
            report.rows_outside_pilot += len(members)
            continue
        if len(key) == 1:
            report.pairs_skipped.append(f"{sorted(key)[0]}: pair of a name with itself")
            continue

        src_norm, src_drug = matched[0]
        dst_norm = next(name for name in sorted(key) if name != src_norm)
        dst_drug, dst_status = sides[dst_norm]
        if dst_status == "matched" and dst_drug is not None:
            dst_id = f"drug:{dst_drug}"
            covered.add(dst_drug)
        else:
            dst_id = f"partner:{dst_norm}"
            store.add_node(
                dst_id,
                "InteractionPartner",
                name=_printed(members, dst_norm),
                match_status=dst_status,
            )
            partner_ids.add(dst_id)
        covered.add(src_drug)

        first_number, first_row = min(members, key=lambda item: item[0])
        levels = {(row.get("level") or "").strip() for _, row in members}
        raws = {(row.get("level_raw") or "").strip() for _, row in members}
        attrs: dict[str, Any] = {
            "source_version": (first_row.get("version") or "").strip(),
            "dci_printed": _printed(members, src_norm),
        }
        if len(levels) > 1 or len(raws) > 1:
            attrs.update(level="", level_raw="", level_conflict=True, level_raws_seen=sorted(raws))
            report.pairs_level_conflict += 1
        else:
            level, raw = next(iter(levels)), next(iter(raws))
            attrs.update(level=level, level_raw=raw)
            if not level and raw:
                report.pairs_composite_level += 1
            elif not level:
                report.pairs_missing_level += 1
        if pilot[src_drug] == "to_verify":
            attrs["pilot_status"] = "to_verify"

        numbers = ",".join(str(n) for n, _ in sorted(members, key=lambda m: m[0]))
        provenance: dict[str, Any] = {
            "doc_id": doc_id,
            "row_ref": f"{csv_name} data_rows={numbers} sha256_16={source_prefix}",
        }
        page = (first_row.get("source_page") or "").strip()
        if page.isdigit():
            provenance.update(page=int(page), page_base=0)
        store.add_edge(f"drug:{src_drug}", "INTERACTS_WITH", dst_id, provenance, **attrs)
        report.edges += 1
        report.pairs += 1

    report.partners = len(partner_ids)
    report.pilot_without_pair = [name for name in pilot if name not in covered]
    return report
