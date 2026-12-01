"""Answer chain v0: question -> detection -> retrieval -> LLM -> checks.

Order of gates (all deterministic except the LLM call):
1. out-of-scope category is refused by code, before any LLM call;
2. nothing retrieved: refuse, no LLM call;
3. the LLM answers from the passages, as JSON (contract section 8.2);
4. every quote must be a substring of a retrieved passage;
5. every number must appear in the cited passages (check_numbers).
A failed gate blocks the answer and says why. Nothing is shown without a source.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol

from pharmeazor.answer.parse import (
    SYSTEM,
    ParsedAnswer,
    _squash,
    build_prompt,
    check_quotes,
    parse_answer,
)
from pharmeazor.retrieve.base import Hit, Retriever
from pharmeazor.verify.number_check import check_numbers

Detector = Callable[[str], tuple[str | None, str | None]]

# gpt-oss spends part of the budget on hidden reasoning: 800 cut the JSON.
MAX_OUTPUT_TOKENS = 1500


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


def run_chain(
    question: str,
    retriever: Retriever,
    detector: Detector,
    llm: LLM,
    k: int = 3,
) -> ChainResult:
    drug, category = detector(question)
    base = {"question": question, "drug": drug, "category": category}

    if category == "out_of_scope":
        return ChainResult(
            status="refused",
            reason="question hors perimetre (conseil, diagnostic ou prescription)",
            **base,
        )

    hits: list[Hit] = retriever.search(question, k, drug=drug, category=category)
    ids = [h.passage_id for h in hits]
    if not hits:
        return ChainResult(status="refused", reason="aucun passage trouve", hits=ids, **base)

    reply = llm.chat(build_prompt(question, hits), system=SYSTEM, max_tokens=MAX_OUTPUT_TOKENS)
    cached = bool(reply.get("cached"))
    parsed: ParsedAnswer = parse_answer(reply["text"])
    common = {"hits": ids, "cached": cached, **base}

    if parsed.error:
        return ChainResult(
            status="blocked", reason=f"reponse du modele illisible: {parsed.error}", **common
        )
    if parsed.refusal is not None:
        return ChainResult(status="refused", reason=parsed.refusal, **common)

    problems = check_quotes(parsed, hits)
    if problems:
        return ChainResult(status="blocked", reason="; ".join(problems), **common)

    cited_texts = [
        h.text
        for h in hits
        if any(
            c.get("doc_id") == h.doc_id and _squash(c.get("quote", "")) in _squash(h.text)
            for c in parsed.citations
        )
    ]
    check = check_numbers(parsed.answer, cited_texts)
    if not check.ok:
        return ChainResult(
            status="blocked",
            reason="nombre non verifie dans les passages cites",
            unsupported_numbers=check.unsupported,
            **common,
        )

    return ChainResult(
        status="answered",
        answer=parsed.answer,
        citations=parsed.citations,
        **common,
    )


def to_json(result: ChainResult) -> str:
    return json.dumps(result.__dict__, ensure_ascii=False, indent=2)
