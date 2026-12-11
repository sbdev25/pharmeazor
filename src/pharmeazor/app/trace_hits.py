"""Rebuild, from the trace, the passages the model received."""

from __future__ import annotations

from pharmeazor.retrieve.base import Hit


def trace_hits(trace: list[dict], passages_by_id: dict[str, dict]) -> list[Hit]:
    ids = [
        item["passage_id"]
        for step in trace
        if step.get("step") == "retrieve"
        for item in step.get("passages", [])
    ]
    found = [passages_by_id[i] for i in ids]
    return [Hit(p["passage_id"], p["doc_id"], p.get("page"), 0.0, p["text"]) for p in found]
