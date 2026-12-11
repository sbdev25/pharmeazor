"""Ask one question through the orchestrator and save the result with its trace.

Usage (repo root): python scripts\\ask_agent.py --question TEXT --out FILE [--method M]
A question that is not cached makes one live model call. The output holds quotes
from the sources, so keep it out of Git.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from pharmeazor.answer.agent import run_agent
from pharmeazor.answer.base_retriever import METHODS, build_base
from pharmeazor.answer.chain import to_json
from pharmeazor.app.trace_view import trace_lines
from pharmeazor.kg.store import GraphStore
from pharmeazor.llm.client import GroqClient
from pharmeazor.retrieve.bm25 import load_passages
from pharmeazor.retrieve.detected import Detector, load_known, load_matcher


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--question", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--method", choices=METHODS, default="bm25")
    parser.add_argument("--graph", default="data/cache/graph.json")
    parser.add_argument("--passages", default="data/cache/passages.jsonl")
    args = parser.parse_args(argv)

    passages = load_passages(args.passages)
    detector = Detector(
        load_matcher("configs/drug_dictionary.csv"), load_known("configs/pilot_set.csv")
    )
    llm = GroqClient()
    result, used = run_agent(
        args.question,
        build_base(args.method, args.passages),
        passages,
        detector,
        llm,
        GraphStore.from_json(args.graph),
    )
    args.out.write_text(to_json(result), encoding="utf-8")
    print("\n".join(trace_lines(result.trace)))
    print(f"retriever: {used.name}")
    print(f"status: {result.status}; reason: {result.reason or '-'}")
    print(f"answer: {result.answer or '-'}")
    print(f"calls: {llm.cache.stats()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
