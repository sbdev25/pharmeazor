"""graph_lookup: follow the graph from a brand or drug name, one traced hop at a time.

Nothing here is a drug fact. Names are matched exactly (after normalize): no
fuzzy match and no class membership is invented. Every hop carries the
provenance stored on its edge, in the trace shape of the task contract.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from pharmeazor.kg.store import GraphStore
from pharmeazor.normalize.text import normalize

NOT_FOUND = "nom absent du graphe (correspondance exacte seulement)"
NO_INTERACTION = (
    "aucune interaction trouvee dans le graphe ; cela ne signifie pas qu'il n'y a pas de risque"
)
HOP_ATTRS = ("level", "level_raw", "source_version", "level_conflict", "pilot_status")


@dataclass
class LookupResult:
    query: str
    other: str | None = None
    found: bool = False
    drugs: list[str] = field(default_factory=list)
    hops: list[dict[str, Any]] = field(default_factory=list)
    doc_ids: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _label(store: GraphStore, node_id: str) -> str:
    return store.get_node(node_id)["attrs"].get("name") or node_id


def _find(store: GraphStore, node_type: str, name: str) -> list[str]:
    wanted = normalize(name)
    return [
        node["id"]
        for node in store.nodes(node_type)
        if normalize(node["attrs"].get("name")) == wanted
    ]


def _hop(store: GraphStore, edge: dict[str, Any]) -> dict[str, Any]:
    hop = {
        "step": "hop",
        "from": _label(store, edge["src"]),
        "relation": edge["rel"],
        "to": _label(store, edge["dst"]),
        "provenance": dict(edge["provenance"]),
    }
    attrs = {k: v for k, v in edge["attrs"].items() if k in HOP_ATTRS and v not in ("", None)}
    if attrs:
        hop["attrs"] = attrs
    return hop


def graph_lookup(store: GraphStore, name: str, other: str | None = None) -> LookupResult:
    """Brand or DCI -> drug -> documents and interactions (only with `other` if given)."""
    result = LookupResult(query=name, other=other)
    drug_ids = _find(store, "Drug", name)
    if not drug_ids:
        for brand_id in _find(store, "Brand", name):
            for edge in store.edges_of(brand_id, "BRAND_OF"):
                result.hops.append(_hop(store, edge))
                drug_ids.append(edge["dst"])
    drug_ids = sorted(set(drug_ids))
    if not drug_ids:
        result.notes.append(NOT_FOUND)
        return result

    result.found = True
    result.drugs = [_label(store, d) for d in drug_ids]
    other_norm = normalize(other) if other else None
    if other:
        for brand_id in _find(store, "Brand", other):
            for edge in store.edges_of(brand_id, "BRAND_OF"):
                result.hops.append(_hop(store, edge))
                other_norm = normalize(_label(store, edge["dst"]))

    interactions = 0
    for drug_id in drug_ids:
        for edge in store.edges_of(drug_id, "DOCUMENTS"):
            result.hops.append(_hop(store, edge))
        for edge in store.edges_of(drug_id, "INTERACTS_WITH"):
            end = edge["dst"] if edge["src"] == drug_id else edge["src"]
            if other_norm and normalize(_label(store, end)) != other_norm:
                continue
            result.hops.append(_hop(store, edge))
            interactions += 1
    if not interactions:
        result.notes.append(NO_INTERACTION)
    result.doc_ids = sorted({h["provenance"]["doc_id"] for h in result.hops})
    return result
