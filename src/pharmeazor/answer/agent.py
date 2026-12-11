"""Rule-based orchestrator around the answer chain (the chain itself is not changed).

Rules choose the route. On the graph route, graph hops only decide which extra
documents are searched: the model still writes from passages, so quotes and
numbers are checked as before. Every route and hop goes into the trace.
"""

from __future__ import annotations

import re
from typing import Any

from pharmeazor.answer.chain import ChainResult, run_chain
from pharmeazor.kg.lookup import graph_lookup
from pharmeazor.kg.store import GraphStore
from pharmeazor.normalize.text import normalize
from pharmeazor.retrieve.base import Hit, Retriever
from pharmeazor.retrieve.bm25_retriever import Bm25Retriever

INTERACTION_CATEGORY = "interactions"


def names_in_question(store: GraphStore, question: str) -> list[str]:
    """Drug, brand and partner names of the graph written in the question (whole words)."""
    text = normalize(question)
    found: list[tuple[int, str]] = []
    for node_type in ("Drug", "Brand", "InteractionPartner"):
        for node in store.nodes(node_type):
            name = node["attrs"].get("name") or ""
            key = normalize(name)
            match = re.search(rf"(?<!\w){re.escape(key)}(?!\w)", text) if key else None
            if match:
                found.append((match.start(), name))
    return list(dict.fromkeys(name for _, name in sorted(found)))


def choose_route(category: str | None, names: list[str]) -> tuple[str, str]:
    if category == "out_of_scope":
        return "retrieve", "hors perimetre : le graphe n'est pas consulte"
    if len(names) >= 2:
        return "graph", "deux noms du graphe dans la question"
    if category == INTERACTION_CATEGORY and names:
        return "graph", "question d'interaction"
    return "retrieve", "un seul nom ou aucun, hors interaction"


def row_passages(hops: list[dict], passages: list[dict]) -> list[Hit]:
    """The passages that are the very rows cited by the interaction hops."""
    wanted: set[tuple[str, str]] = set()
    for hop in hops:
        if hop.get("relation") != "INTERACTS_WITH":
            continue
        rows = re.search(r"data_rows=([\d,]+)", hop["provenance"].get("row_ref", ""))
        for number in rows.group(1).split(",") if rows else []:
            wanted.add((hop["provenance"]["doc_id"], f"csv_row={number};"))
    return [
        Hit(p["passage_id"], p["doc_id"], p.get("page"), 1.0, p["text"])
        for p in passages
        if (p["doc_id"], str(p.get("locator", "")).split(" ")[0]) in wanted
    ]


class GraphRetriever:
    """Alternate passages from the graph's documents with the base retriever's."""

    def __init__(self, base: Retriever, passages: list[dict], doc_ids: list[str]):
        self.base = base
        self.terms = ""
        self.pinned: list[Hit] = []
        subset = [p for p in passages if p["doc_id"] in set(doc_ids)]
        self.linked = Bm25Retriever(subset) if subset else None
        self.name = f"{base.name}+graph" if subset else base.name

    def search(
        self,
        query: str,
        k: int = 3,
        *,
        drug: str | None = None,
        category: str | None = None,
    ) -> list[Hit]:
        base = self.base.search(query, k, drug=drug, category=category)
        linked = self.linked.search(f"{query} {self.terms}".strip(), k) if self.linked else []
        merged: dict[str, Hit] = {h.passage_id: h for h in self.pinned}
        for rank in range(k):
            for hits in (linked, base):
                if rank < len(hits):
                    merged.setdefault(hits[rank].passage_id, hits[rank])
        return list(merged.values())[:k]


def run_agent(
    question: str,
    retriever: Retriever,
    passages: list[dict],
    detector: Any,
    llm: Any,
    store: GraphStore,
    k: int = 3,
) -> tuple[ChainResult, Retriever]:
    """Return the chain result (trace completed) and the retriever that was used."""
    drug, category = detector(question)
    names = names_in_question(store, question)
    route, reason = choose_route(category, names)
    steps: list[dict] = [{"step": "route", "route": route, "reason": reason}]
    used = retriever
    asked = question

    if route == "graph":
        other = names[1] if len(names) > 1 else None
        looked = graph_lookup(store, names[0], other)
        if not looked.found and other:
            looked = graph_lookup(store, other, names[0])
        steps.extend(looked.hops)
        brands = [f"{h['from']} = {h['to']}" for h in looked.hops if h["relation"] == "BRAND_OF"]
        if brands:
            fact = f"Nomenclature : {'; '.join(brands)}."
            asked = f"{question} ({fact})"
            steps.append({"step": "graph_fact", "note": fact})
        steps.extend({"step": "graph_note", "note": note} for note in looked.notes)
        used = GraphRetriever(retriever, passages, looked.doc_ids)
        used.terms = " ".join(dict.fromkeys([*looked.drugs, *names]))
        if len(names) > 1:
            used.pinned = row_passages(looked.hops, passages)
        if drug is None and looked.drugs:
            drug = looked.drugs[0]
        # The drug filter of one drug would hide the second drug's documents.
        if other:
            drug = None

    result = run_chain(asked, used, lambda _: (drug, category), llm, k)
    result.trace[1:1] = steps
    return result, used
