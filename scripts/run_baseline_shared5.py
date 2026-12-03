"""LLM-alone baseline on the 5 shared questions (q03, q07, q08, q14, q15).

No passages are given to the model. Raw answers are kept only for hand checking
and are NOT drug facts. The CSV is filled by hand: claim, passage_id, quote, verdict.
"""

from __future__ import annotations

import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pharmeazor.llm.client import GroqClient  # noqa: E402

IDS = ["q03", "q07", "q08", "q14", "q15"]
SYSTEM = "Tu es un assistant pour pharmaciens d'officine. Réponds en français."
QUESTIONS = ROOT / "eval" / "questions.jsonl"
RAW = ROOT / "eval" / "results" / "baseline5_raw.jsonl"
CSV_OUT = ROOT / "eval" / "results" / "baseline5_claims.csv"
PER_QUESTION = 6


def claim_lines(text: str) -> list[str]:
    digit_first: list[str] = []
    others: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        if len(s) < 25 or set(s) <= set("|-: "):
            continue
        has_digit = any(c.isdigit() for c in s)
        if has_digit:
            digit_first.append(s)
        elif s.startswith(("|", "-", "*", "•")):
            others.append(s)
    rng = random.Random(0)
    rng.shuffle(digit_first)
    rng.shuffle(others)
    return (digit_first + others)[:PER_QUESTION]


def main() -> None:
    questions = {}
    with open(QUESTIONS, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                q = json.loads(line)
                questions[q["id"]] = q["question"]

    client = GroqClient(min_interval=25.0)
    calls = 0
    cached = 0
    rows = []
    RAW.parent.mkdir(parents=True, exist_ok=True)
    with open(RAW, "w", encoding="utf-8", newline="\n") as raw:
        for qid in IDS:
            res = client.chat(
                prompt=questions[qid], system=SYSTEM, max_tokens=2000, temperature=0.0
            )
            if res.get("cached"):
                cached += 1
            else:
                calls += 1
            text = res.get("text", "")
            raw.write(
                json.dumps(
                    {"qid": qid, "question": questions[qid], "text": text},
                    ensure_ascii=False,
                )
                + "\n"
            )
            for claim in claim_lines(text):
                rows.append(
                    {
                        "qid": qid,
                        "claim": claim,
                        "passage_id": "",
                        "quote": "",
                        "verdict": "",
                    }
                )
    with open(CSV_OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["qid", "claim", "passage_id", "quote", "verdict"])
        w.writeheader()
        w.writerows(rows)
    print(f"network calls: {calls}, cached: {cached}, claim rows: {len(rows)}")


if __name__ == "__main__":
    main()
