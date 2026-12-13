"""Graph option on the annotated development questions, retrieval only (no model call).

A fake model refuses, and the retrieved passages are read from the trace.
Modes: no filter, and the filter detected by the system (what the app does).
Oracle modes are not run: they replace the detection that the graph route needs.
"""

from __future__ import annotations

import json
import sys

from compare_retrieval import load_annotated

from pharmeazor.answer.agent import run_agent
from pharmeazor.answer.chain import run_chain
from pharmeazor.answer.local_embed import load_index, load_model
from pharmeazor.kg.store import GraphStore
from pharmeazor.retrieve.bm25 import load_passages
from pharmeazor.retrieve.bm25_retriever import Bm25Retriever
from pharmeazor.retrieve.detected import Detector, load_known, load_matcher
from pharmeazor.retrieve.hybrid import HybridRetriever

K = 3
PASSAGES = "data/cache/passages.jsonl"
REFUSAL = {"answer": "", "citations": [], "refusal": "measure only"}


class FakeLLM:
    def chat(self, prompt, system=None, max_tokens=800, temperature=0.0):
        return {"text": json.dumps(REFUSAL), "cached": True}


class Unfiltered:
    def __init__(self, base):
        self.base = base
        self.name = base.name

    def search(self, query, k=3, *, drug=None, category=None):
        return self.base.search(query, k)


def retrieved(result) -> list[str]:
    for step in result.trace:
        if step.get("step") == "retrieve":
            return [p["passage_id"] for p in step["passages"]]
    return []


def route_of(result) -> str:
    for step in result.trace:
        if step.get("step") == "route":
            return step["route"]
    return "-"


def hit(question: dict, top: list[str]) -> bool:
    refs = question.get("reference_passage") or []
    if isinstance(refs, str):
        refs = [refs]
    return any(pid in set(refs) for pid in top)


def main() -> None:
    questions = load_annotated(sys.argv[1])
    passages = load_passages(PASSAGES)
    detector = Detector(
        load_matcher("configs/drug_dictionary.csv"), load_known("configs/pilot_set.csv")
    )
    store = GraphStore.from_json("data/cache/graph.json")
    bm25 = Bm25Retriever.from_file(PASSAGES)
    emb = load_index(PASSAGES, "data/cache", load_model())
    bases = {"BM25": bm25, "Embeddings": emb, "Hybride": HybridRetriever([bm25, emb])}

    rows = []
    for q in questions:
        row = {"id": q["id"], "source": q.get("reference_source")}
        for name, base in bases.items():
            top = [h.passage_id for h in base.search(q["question"], K)]
            row[(name, "plain", "none")] = hit(q, top)
            plain = run_chain(q["question"], base, detector, FakeLLM(), K)
            row[(name, "plain", "det")] = hit(q, retrieved(plain))
            for mode, retriever in (("none", Unfiltered(base)), ("det", base)):
                result, _ = run_agent(
                    q["question"], retriever, passages, detector, FakeLLM(), store, K
                )
                row[(name, "graph", mode)] = hit(q, retrieved(result))
                row["route"] = route_of(result)
        rows.append(row)

    n = len(rows)
    print(f"## Graph option, top-{K}, n = {n} annotated questions, development set\n")
    print("| Mode | BM25 | Embeddings | Hybrid | Graph+BM25 | Graph+Embeddings | Graph+Hybrid |")
    print("|---|---|---|---|---|---|---|")
    for label, mode in (("no filter", "none"), ("detected filter (realistic)", "det")):
        cells = [sum(r[(b, "plain", mode)] for r in rows) for b in bases]
        cells += [sum(r[(b, "graph", mode)] for r in rows) for b in bases]
        print(f"| {label} | " + " | ".join(f"{c} of {n}" for c in cells) + " |")
    routed = [r for r in rows if r["route"] == "graph"]
    print(f"\nQuestions that took the graph route: {len(routed)} of {n}")
    print("\n| id | source | route | plain BM25 | graph BM25 | plain Hybrid | graph Hybrid |")
    print("|---|---|---|---|---|---|---|")
    for r in routed:
        marks = [r[("BM25", "plain", "det")], r[("BM25", "graph", "det")]]
        marks += [r[("Hybride", "plain", "det")], r[("Hybride", "graph", "det")]]
        print(
            f"| {r['id']} | {r['source']} | graph | "
            + " | ".join("hit" if m else "-" for m in marks)
            + " |"
        )
    print("\nControl: published no-filter values are BM25 7, Embeddings 9, Hybrid 8 of 21.")


if __name__ == "__main__":
    main()
