"""Minimal knowledge graph store (networkx) with mandatory provenance.

An edge can only be added with provenance. Node types and relation names are
declared once, here, so a rename in the ontology is a change in one place.
The store checks the SHAPE of the provenance. Checking that a quote really
appears in a source text is the job of the code that builds the graph.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import networkx as nx

logger = logging.getLogger(__name__)

NODE_TYPES = frozenset(
    {
        "Drug",
        "Brand",
        "Document",
        "Section",
        "InteractionClass",
        "InteractionPartner",
        "Disagreement",
    }
)
RELATIONS = frozenset(
    {
        "BRAND_OF",
        "DOCUMENTS",
        "HAS_SECTION",
        "INTERACTS_WITH",
        "CONTRAINDICATED_WITH",
        "CONFLICTS_WITH",
        "SUPERSEDES",
    }
)
PROVENANCE_FIELDS = frozenset({"doc_id", "page", "page_base", "quote", "row_ref"})


class ProvenanceError(ValueError):
    """An edge was added without valid provenance."""


def _non_empty_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def check_provenance(provenance: object) -> dict[str, Any]:
    """Return a copy of a valid provenance dict, or raise ProvenanceError.

    Required: doc_id, and at least one of quote or row_ref.
    Optional: page (an int), but then page_base (0 or 1) is required, because
    the numbering depends on the source (ingested text 1-based, ANSM 0-based).
    A table row (nomenclature, manifest) is cited with row_ref and no page.
    """
    if not isinstance(provenance, dict) or not provenance:
        raise ProvenanceError("provenance is required and must be a dict")

    unknown = set(provenance) - PROVENANCE_FIELDS
    if unknown:
        raise ProvenanceError(f"unknown provenance fields: {sorted(unknown)}")

    if not _non_empty_text(provenance.get("doc_id")):
        raise ProvenanceError("provenance needs a non-empty doc_id")

    has_quote = _non_empty_text(provenance.get("quote"))
    has_row_ref = _non_empty_text(provenance.get("row_ref"))
    if not (has_quote or has_row_ref):
        raise ProvenanceError("provenance needs a non-empty quote or row_ref")

    page = provenance.get("page")
    page_base = provenance.get("page_base")
    if page is None:
        if page_base is not None:
            raise ProvenanceError("page_base given without page")
    else:
        if isinstance(page, bool) or not isinstance(page, int):
            raise ProvenanceError("page must be an int")
        if isinstance(page_base, bool) or page_base not in (0, 1):
            raise ProvenanceError("page needs page_base 0 or 1")
        if page < page_base:
            raise ProvenanceError("page is below its page_base")

    return dict(provenance)


class GraphStore:
    """In-memory graph with typed nodes and provenance-checked edges."""

    def __init__(self) -> None:
        self._graph: nx.MultiDiGraph = nx.MultiDiGraph()

    # ---------- nodes ----------

    def add_node(self, node_id: str, node_type: str, **attrs: Any) -> None:
        """Add a node, or update the attributes of an existing node of the same type."""
        if not _non_empty_text(node_id):
            raise ValueError("node id must be a non-empty string")
        if node_type not in NODE_TYPES:
            raise ValueError(f"unknown node type: {node_type!r}")
        if self._graph.has_node(node_id):
            existing = self._graph.nodes[node_id]["type"]
            if existing != node_type:
                raise ValueError(f"node {node_id!r} already exists with type {existing!r}")
            self._graph.nodes[node_id]["attrs"].update(attrs)
            return
        self._graph.add_node(node_id, type=node_type, attrs=dict(attrs))

    def has_node(self, node_id: str) -> bool:
        return self._graph.has_node(node_id)

    def get_node(self, node_id: str) -> dict[str, Any]:
        if not self._graph.has_node(node_id):
            raise KeyError(node_id)
        data = self._graph.nodes[node_id]
        return {"id": node_id, "type": data["type"], "attrs": dict(data["attrs"])}

    def nodes(self, node_type: str | None = None) -> list[dict[str, Any]]:
        return [
            self.get_node(node_id)
            for node_id, data in self._graph.nodes(data=True)
            if node_type is None or data["type"] == node_type
        ]

    # ---------- edges ----------

    def add_edge(
        self,
        src: str,
        rel: str,
        dst: str,
        provenance: dict[str, Any] | None,
        **attrs: Any,
    ) -> None:
        """Add an edge. Raises ProvenanceError if provenance is missing or invalid."""
        checked = check_provenance(provenance)
        if rel not in RELATIONS:
            raise ValueError(f"unknown relation: {rel!r}")
        for node_id in (src, dst):
            if not self._graph.has_node(node_id):
                raise KeyError(f"unknown node: {node_id!r}")
        self._graph.add_edge(src, dst, rel=rel, provenance=checked, attrs=dict(attrs))

    def edges(self, rel: str | None = None) -> list[dict[str, Any]]:
        return [
            self._edge_dict(src, dst, data)
            for src, dst, data in self._graph.edges(data=True)
            if rel is None or data["rel"] == rel
        ]

    def edges_of(self, node_id: str, rel: str | None = None) -> list[dict[str, Any]]:
        """Edges leaving or entering a node (outgoing first)."""
        if not self._graph.has_node(node_id):
            raise KeyError(node_id)
        found = [
            self._edge_dict(src, dst, data)
            for src, dst, data in self._graph.out_edges(node_id, data=True)
        ]
        found += [
            self._edge_dict(src, dst, data)
            for src, dst, data in self._graph.in_edges(node_id, data=True)
            if src != node_id
        ]
        return [edge for edge in found if rel is None or edge["rel"] == rel]

    def neighbors(self, node_id: str, rel: str | None = None) -> list[str]:
        """Ids of nodes linked to node_id by an edge in either direction."""
        ids = set()
        for edge in self.edges_of(node_id, rel):
            ids.add(edge["dst"] if edge["src"] == node_id else edge["src"])
        return sorted(ids)

    @staticmethod
    def _edge_dict(src: str, dst: str, data: dict[str, Any]) -> dict[str, Any]:
        return {
            "src": src,
            "rel": data["rel"],
            "dst": dst,
            "provenance": dict(data["provenance"]),
            "attrs": dict(data["attrs"]),
        }

    # ---------- JSON export ----------

    def to_json(self, path: str | Path) -> None:
        """Write the graph as UTF-8 JSON. The output file must stay git-ignored."""
        payload = {"nodes": self.nodes(), "edges": self.edges()}
        Path(path).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        logger.info(
            "graph written: %d nodes, %d edges", len(payload["nodes"]), len(payload["edges"])
        )

    @classmethod
    def from_json(cls, path: str | Path) -> GraphStore:
        """Load a graph; every edge goes through add_edge, so provenance is re-checked."""
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        store = cls()
        for node in payload["nodes"]:
            store.add_node(node["id"], node["type"], **node["attrs"])
        for edge in payload["edges"]:
            store.add_edge(
                edge["src"], edge["rel"], edge["dst"], edge["provenance"], **edge["attrs"]
            )
        return store
