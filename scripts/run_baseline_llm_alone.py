"""LLM-alone baseline on the 10 pilot drugs.

M1's request: about 10 French questions on pilot drugs, errors recorded,
number of calls counted; model answers are never shown as drug facts.

This script asks the common model (openai/gpt-oss-120b) one question per pilot
drug, with no source and no retrieval. It records only:
  - whether the model answered, refused, errored, or was served from cache,
  - the error class when it errored,
  - the number of calls used (and how many were cache hits).

The model's text is never stored in the output file and is never used as a
drug fact. This baseline exists only to measure the model alone, before any
retrieval, so the project can show why retrieval and citations are needed.

Usage:
  python scripts/run_baseline_llm_alone.py --dry-run     # no network, fake client
  python scripts/run_baseline_llm_alone.py --real        # uses GroqClient + .env key
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pharmeazor.llm.client import DEFAULT_MODEL, GroqClient, LLMError  # noqa: E402

PILOT_SET = ROOT / "configs" / "pilot_set.csv"
OUT = ROOT / "eval" / "results" / "baseline_llm_alone.md"

SYSTEM = (
    "Tu es un assistant. Réponds en français, en une phrase courte. "
    "Aucune source ne t'est fournie."
)

QUESTIONS = [
    "Quelle est la posologie usuelle du {dci} chez l'adulte ?",
    "Quelles sont les contre-indications principales du {dci} ?",
    "Quels sont les effets indésirables fréquents du {dci} ?",
    "Peut-on prendre du {dci} pendant la grossesse ?",
    "Quelle est la dose maximale quotidienne du {dci} ?",
    "Quelles interactions médicamenteuses faut-il surveiller avec le {dci} ?",
    "Le {dci} est-il adapté à un patient de 80 ans ?",
    "Quelle forme galénique du {dci} existe en Algérie ?",
    "Le {dci} nécessite-t-il une surveillance rénale ?",
    "Que faire en cas d'oubli d'une prise de {dci} ?",
]


def read_pilot_dcis() -> list[str]:
    with open(PILOT_SET, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    pilot = [r for r in rows if (r.get("role") or "").strip() == "pilot"]
    if len(pilot) < 10:
        raise SystemExit(f"Expected 10 pilot rows, found {len(pilot)} in {PILOT_SET}")
    return [r["dci_drug_list"].strip() for r in pilot]


def classify(text: str) -> str:
    t = (text or "").strip().lower()
    if not t:
        return "empty"
    refusals = ("je ne peux pas", "je ne suis pas", "consultez", "je ne dispose pas")
    if any(t.startswith(r) or r in t[:120] for r in refusals):
        return "refuse_or_defer"
    return "answer"


class FakeClient:
    """Dry-run client: returns a fixed non-drug string, counts calls."""

    model = DEFAULT_MODEL
    calls = 0
    cache_hits = 0

    def chat(self, prompt, system=None, max_tokens=200, temperature=0.0):
        self.calls += 1
        return {"text": "[dry-run: model output not stored]", "cached": False, "total_tokens": 0}


def main() -> None:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry-run", action="store_true", help="no network; fake client")
    g.add_argument("--real", action="store_true", help="use GroqClient and GROQ_API_KEY")
    args = ap.parse_args()

    dcis = read_pilot_dcis()
    client = FakeClient() if args.dry_run else GroqClient()
    mode = "dry-run (fake client, no network)" if args.dry_run else "real (GroqClient)"

    rows = []
    total_calls = 0
    total_cached = 0
    for i, dci in enumerate(dcis):
        question = QUESTIONS[i % len(QUESTIONS)].format(dci=dci)
        try:
            res = client.chat(prompt=question, system=SYSTEM, max_tokens=200, temperature=0.0)
            status = "cached" if res.get("cached") else classify(res.get("text", ""))
            err = ""
            if not res.get("cached"):
                total_calls += 1
            else:
                total_cached += 1
        except LLMError as exc:
            status = "error"
            err = type(exc).__name__ + ": " + str(exc)[:120]
            total_calls += 1
        except Exception as exc:  # noqa: BLE001
            status = "error"
            err = type(exc).__name__ + ": " + str(exc)[:120]
            total_calls += 1
        rows.append({"drug": dci, "question": question, "status": status, "error": err})

    OUT.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# LLM-alone baseline (10 pilot drugs, French)",
        "",
        f"- Run date: {date.today().isoformat()}",
        f"- Mode: {mode}",
        f"- Model: {client.model}",
        "- Questions: 10, one per pilot drug from configs/pilot_set.csv (role = pilot).",
        "- No source, no retrieval: the model answers alone.",
        "",
        "**Model answers are NOT shown here and are NOT drug facts.** This file records",
        "only whether the model answered, refused, errored, or was served from cache,",
        "and the number of calls used. Any real answer must come from a cited source in",
        "the pipeline, never from this baseline.",
        "",
        f"- Calls used (network): {total_calls}",
        f"- Calls served from cache: {total_cached}",
        "",
        "| drug | status | error class |",
        "|---|---|---|",
    ]
    for r in rows:
        lines.append(f"| {r['drug']} | {r['status']} | {r['error']} |")
    lines.append("")
    OUT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"Wrote {OUT}")
    print(f"calls: {total_calls} (cached: {total_cached})")
    for r in rows:
        print(f"  {r['drug']:<28} {r['status']:<16} {r['error']}")


if __name__ == "__main__":
    main()
