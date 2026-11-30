"""Run the answer chain on a few annotated questions (real LLM calls, cached).

Usage: python scripts/run_chain.py q03 q07 q08 q14 q15
Prints status, reason, citations and the call counter. Development set.
"""

import json
import sys
from pathlib import Path

from pharmeazor.answer.chain import run_chain
from pharmeazor.llm.client import GroqClient
from pharmeazor.retrieve.bm25_retriever import Bm25Retriever
from pharmeazor.retrieve.detected import Detector, load_known, load_matcher


def main() -> None:
    ids = sys.argv[1:] or ["q03", "q07", "q08", "q14", "q15"]
    questions = {}
    for line in Path("eval/questions.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            q = json.loads(line)
            questions[q["id"]] = q
    retriever = Bm25Retriever.from_file("data/cache/passages.jsonl")
    detector = Detector(
        load_matcher("configs/drug_dictionary.csv"), load_known("configs/pilot_set.csv")
    )
    llm = GroqClient()
    for qid in ids:
        q = questions[qid]
        r = run_chain(q["question"], retriever, detector, llm)
        print("==", qid, q["question"])
        print("status:", r.status, "| cached:", r.cached, "| drug:", r.drug, "| cat:", r.category)
        print("retrieved:", r.hits)
        print("reason:", r.reason)
        print("answer:", r.answer)
        for c in r.citations:
            print("  cite:", c.get("doc_id"), c.get("page"), repr(c.get("quote", ""))[:120])
        if r.unsupported_numbers:
            print("  unsupported numbers:", r.unsupported_numbers)
        print("reference passages:", q.get("reference_passage"))
    print("calls:", llm.cache.stats())


if __name__ == "__main__":
    main()
