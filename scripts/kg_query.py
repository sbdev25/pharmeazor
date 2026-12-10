"""Run one graph query and print its trace.

Usage: python scripts\\kg_query.py --graph GRAPH.json --name NAME [--other NAME]
The graph file comes from scripts/run_kg_real.py and stays out of Git.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
from pathlib import Path

from pharmeazor.kg.lookup import graph_lookup
from pharmeazor.kg.store import GraphStore


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", required=True, type=Path)
    parser.add_argument("--name", required=True)
    parser.add_argument("--other", default=None)
    args = parser.parse_args(argv)
    result = graph_lookup(GraphStore.from_json(args.graph), args.name, args.other)
    print(json.dumps(dataclasses.asdict(result), ensure_ascii=False, indent=2))
    return 0 if result.found else 1


if __name__ == "__main__":
    raise SystemExit(main())
