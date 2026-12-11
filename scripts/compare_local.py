"""Run the compare_retrieval.py metric with locally encoded passages and questions."""

from __future__ import annotations

import sys

from compare_retrieval import load_annotated, print_report, run

from pharmeazor.answer.local_embed import load_index, load_model


def main() -> None:
    questions = load_annotated(sys.argv[1])
    index = load_index("data/cache/passages.jsonl", "data/cache", load_model())
    for q in questions:
        index.query_vectors[q["id"]] = index._query_vector(q["question"])
    print_report(run(questions, index))


if __name__ == "__main__":
    main()
