"""Write graph queries and their hops to a Markdown file (UTF-8).

Usage: python scripts\\kg_report.py --graph GRAPH.json --out docs\\graph_queries.md
       --query NAME --query NAME:OTHER
"""

from __future__ import annotations

import argparse
from pathlib import Path

from pharmeazor.kg.lookup import LookupResult, graph_lookup
from pharmeazor.kg.store import GraphStore

HEADER = """# Requêtes d'exemple sur le graphe

Produit par scripts/kg_report.py à partir du graphe réel (graph.json, hors Git).
Interactions : ANSM, Thésaurus des interactions, version du 15 septembre 2023
(version ancienne, à ne pas présenter comme actuelle).
Une provenance bien formée ne prouve pas que le contenu est correct. L'absence
d'interaction dans le graphe ne signifie pas absence de risque.
"""


def section(number: int, result: LookupResult) -> str:
    title = result.query if not result.other else f"{result.query} + {result.other}"
    lines = [
        f"## Requête {number} : {title}",
        "",
        f"Substance(s) : {', '.join(result.drugs) or 'aucune'}",
        "",
        "| # | De | Relation | Vers | Niveau (ANSM) | Provenance |",
        "|---|---|---|---|---|---|",
    ]
    for index, hop in enumerate(result.hops, start=1):
        source = hop["provenance"]
        ref = f"{source['doc_id']} ; {source.get('row_ref', '')}"
        if "page" in source:
            ref += f" ; page {source['page']} (base {source['page_base']})"
        level = hop.get("attrs", {}).get("level", "")
        lines.append(
            f"| {index} | {hop['from']} | {hop['relation']} | {hop['to']} | {level} | {ref} |"
        )
    lines += [""] + [f"Note : {note}" for note in result.notes]
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--query", required=True, action="append")
    args = parser.parse_args(argv)
    store = GraphStore.from_json(args.graph)
    parts = [HEADER]
    for number, query in enumerate(args.query, start=1):
        name, _, other = query.partition(":")
        result = graph_lookup(store, name, other or None)
        parts.append(section(number, result))
        print(f"{query}: found={result.found}, hops={len(result.hops)}")
    args.out.write_text("\n".join(parts), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
