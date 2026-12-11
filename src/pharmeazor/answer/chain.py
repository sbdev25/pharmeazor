"""Answer chain v1: question -> detection -> retrieval -> LLM -> checks, with a trace.

Order of gates (all deterministic except the LLM call):
1. out-of-scope category is refused by code, before any LLM call;
2. nothing retrieved: refuse, no LLM call;
3. the LLM answers from the passages, as JSON (contract section 8.2);
4. a quote joined with "..." is blocked (one contiguous fragment per citation);
5. every quote must be a substring of a retrieved passage;
6. every number must appear in the cited quotes (check_numbers).
A failed gate blocks the answer and says why. Nothing is shown without a source.
The trace is built by code, never by the model.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol

from pharmeazor.answer.parse import (
    SYSTEM,
    ParsedAnswer,
    build_prompt,
    check_quotes,
    parse_answer,
)
from pharmeazor.retrieve.base import Hit, Retriever
from pharmeazor.verify.number_check import check_numbers
from pharmeazor.verify.patient_age import without_patient_age

Detector = Callable[[str], tuple[str | None, str | None]]

# gpt-oss spends part of the budget on hidden reasoning: 800 cut the JSON.
MAX_OUTPUT_TOKENS = 1500

ELLIPSES = ("...", "\u2026")

# Gate or flag name -> rule id in docs/reasoning_rules.md. Only enforced rules are listed.
GATE_RULES = {
    "out_of_scope": "R8",
    "model_refusal": "R8",
    "continuous_quote": "R4",
    "quote_in_passage": "R4",
    "multiple_documents": "R5",
    "tool:check_numbers": "R7",
}


class LLM(Protocol):
    def chat(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 800,
        temperature: float = 0.0,
    ) -> dict[str, Any]: ...


@dataclass
class ChainResult:
    question: str
    status: str  # answered | refused | blocked
    reason: str = ""
    answer: str = ""
    citations: list[dict] = field(default_factory=list)
    drug: str | None = None
    category: str | None = None
    hits: list[str] = field(default_factory=list)  # passage ids retrieved
    cached: bool | None = None
    unsupported_numbers: list[str] = field(default_factory=list)
    trace: list[dict] = field(default_factory=list)  # produced by code, never by the model


def run_chain(
    question: str,
    retriever: Retriever,
    detector: Detector,
    llm: LLM,
    k: int = 3,
) -> ChainResult:
    trace: list[dict] = []
    drug, category = detector(question)
    trace.append({"step": "detect", "drug": drug, "category": category})
    base = {"question": question, "drug": drug, "category": category}

    def finish(status: str, **kw: Any) -> ChainResult:
        # "applied" = rules whose gate ran in this call, whether it passed or failed.
        keys = [s.get("name") or s["step"] for s in trace]
        rules = sorted({GATE_RULES[k] for k in keys if k in GATE_RULES})
        trace.append({"step": "rules", "applied": rules})
        trace.append({"step": "final", "status": status})
        return ChainResult(status=status, trace=trace, **kw)

    if category == "out_of_scope":
        trace.append({"step": "gate", "name": "out_of_scope", "ok": False})
        return finish(
            "refused",
            reason="question hors perimetre (conseil, diagnostic ou prescription)",
            **base,
        )

    hits: list[Hit] = retriever.search(question, k, drug=drug, category=category)
    ids = [h.passage_id for h in hits]
    trace.append(
        {
            "step": "retrieve",
            "method": getattr(retriever, "name", "unknown"),
            "passages": [
                {"passage_id": h.passage_id, "doc_id": h.doc_id, "page": h.page} for h in hits
            ],
        }
    )
    if not hits:
        trace.append({"step": "gate", "name": "no_passage", "ok": False})
        return finish("refused", reason="aucun passage trouve", hits=ids, **base)

    reply = llm.chat(build_prompt(question, hits), system=SYSTEM, max_tokens=MAX_OUTPUT_TOKENS)
    cached = bool(reply.get("cached"))
    trace.append({"step": "llm", "cached": cached})
    parsed: ParsedAnswer = parse_answer(reply["text"])
    common = {"hits": ids, "cached": cached, **base}

    if parsed.error:
        trace.append({"step": "gate", "name": "parse", "ok": False})
        return finish("blocked", reason=f"reponse du modele illisible: {parsed.error}", **common)
    if parsed.refusal is not None:
        trace.append({"step": "gate", "name": "model_refusal", "ok": False})
        return finish("refused", reason=parsed.refusal, **common)

    quotes = [str(c.get("quote", "")) for c in parsed.citations]
    if any(e in q for q in quotes for e in ELLIPSES):
        trace.append({"step": "gate", "name": "continuous_quote", "ok": False})
        return finish(
            "blocked",
            reason="citation non continue (fragments joints par des points de suspension)",
            **common,
        )

    problems = check_quotes(parsed, hits)
    trace.append({"step": "gate", "name": "quote_in_passage", "ok": not problems})
    if problems:
        return finish("blocked", reason="; ".join(problems), **common)

    doc_ids = sorted({str(c.get("doc_id", "")) for c in parsed.citations})
    if len(doc_ids) > 1:
        trace.append({"step": "flag", "name": "multiple_documents", "doc_ids": doc_ids})

    checked, ages = without_patient_age(parsed.answer, question)
    if ages:
        note = f"age du patient repris de la question, non controle : {ages[0]} ans"
        trace.append({"step": "patient_age", "note": note})
    check = check_numbers(checked, quotes)
    trace.append(
        {"step": "tool:check_numbers", "ok": check.ok, "unsupported": list(check.unsupported)}
    )
    if not check.ok:
        return finish(
            "blocked",
            reason="nombre non verifie dans les citations",
            unsupported_numbers=check.unsupported,
            **common,
        )

    return finish(
        "answered",
        answer=parsed.answer,
        citations=parsed.citations,
        **common,
    )


def to_json(result: ChainResult) -> str:
    return json.dumps(result.__dict__, ensure_ascii=False, indent=2)
