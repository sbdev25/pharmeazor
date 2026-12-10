"""Build the knowledge graph from real local files and print a report.

Usage (paths are arguments; no data and no local path live in this file):
    python scripts\\run_kg_real.py --pilot P --nomenclature N --allowlist A
        --lookup L --manifests M --out O [--ansm S]

Provenance check: a well-formed reference requires doc_id plus quote or
row_ref. If page is supplied, page_base is also required. This does not
prove that the content is correct. Exit code 1 if any edge has invalid
provenance.
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from pharmeazor.kg.build import build_graph, load_pilot, read_csv
from pharmeazor.kg.build_ansm import add_ansm_edges, read_ansm_rows
from pharmeazor.kg.build_brand import add_brand_edges
from pharmeazor.kg.store import GraphStore, ProvenanceError, check_provenance

KNOWN_NODE_TYPES = ("Drug", "Document", "Brand", "InteractionPartner")


def count_nodes(store: GraphStore) -> dict[str, int]:
    counts = {t: len(store.nodes(t)) for t in KNOWN_NODE_TYPES}
    counts["other"] = len(store.nodes()) - sum(counts.values())
    return counts


def count_edges(edges: list[dict[str, Any]]) -> dict[str, int]:
    return dict(Counter(edge["rel"] for edge in edges))


def provenance_problems(edges: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Edges whose provenance is not well formed (shape only, not content)."""
    bad = []
    for edge in edges:
        try:
            check_provenance(edge.get("provenance"))
        except ProvenanceError:
            bad.append(edge)
    return bad


def _describe(report: Any) -> str:
    if dataclasses.is_dataclass(report) and not isinstance(report, type):
        return str(dataclasses.asdict(report))
    return repr(report)


def _find_ansm_doc_id(lookup: list[dict[str, str]], prefix: str) -> str | None:
    for row in lookup:
        if (row.get("raw_sha256_prefix16") or "").lower() == prefix:
            return row["doc_id"]
    return None


def run(args: argparse.Namespace) -> int:
    paths = [args.pilot, args.nomenclature, args.allowlist, args.lookup, args.manifests]
    if args.ansm:
        paths.append(args.ansm)
    missing = [str(p) for p in paths if not Path(p).exists()]
    if missing:
        print(f"missing input: {missing}")
        return 2

    pilot = load_pilot(args.pilot)
    lookup = read_csv(args.lookup)
    nomenclature = read_csv(args.nomenclature)
    allowlist = read_csv(args.allowlist)

    store = GraphStore()
    build_report = build_graph(store, pilot, lookup, args.manifests, args.ansm)
    brand_report = add_brand_edges(store, pilot, nomenclature, allowlist)

    ansm_report = None
    if args.ansm:
        rows = read_ansm_rows(args.ansm)
        prefix = hashlib.sha256(Path(args.ansm).read_bytes()).hexdigest()[:16]
        doc_id = _find_ansm_doc_id(lookup, prefix)
        if doc_id is None:
            print("WARNING: no lookup row matches the ANSM file hash; ANSM skipped")
        else:
            ansm_report = add_ansm_edges(
                store,
                pilot,
                rows,
                doc_id=doc_id,
                csv_name=Path(args.ansm).name,
                source_prefix=prefix,
            )

    edges = store.edges()
    bad = provenance_problems(edges)

    print(f"pilot drugs: {len(pilot)}; nomenclature rows read: {len(nomenclature)}")
    print(f"build_graph: {_describe(build_report)}")
    print(f"nodes: {count_nodes(store)}")
    print(f"edges: {count_edges(edges)}")
    print("--- brand report ---")
    print(brand_report.summary())
    if ansm_report is not None:
        print(f"--- ansm report ---\n{_describe(ansm_report)}")
    print(f"edges with well-formed provenance: {len(edges) - len(bad)} of {len(edges)}")
    print("(shape check only: it does not show that the content is correct)")

    store.to_json(args.out)
    print(f"graph written to {args.out} (keep it out of Git)")
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("pilot", "nomenclature", "allowlist", "lookup", "manifests", "out"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    parser.add_argument("--ansm", type=Path, default=None)
    return run(parser.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
