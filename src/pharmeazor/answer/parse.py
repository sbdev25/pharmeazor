"""Prompt building and answer parsing for the RAG chain (contract section 8.2).

The model must answer ONLY from the numbered passages and return JSON:
{"answer": "...", "citations": [{"doc_id": "...", "page": 1, "quote": "..."}],
 "refusal": null}
Code then checks every quote against the cited passage. No drug fact is
produced here: everything shown comes from the passages.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from pharmeazor.retrieve.base import Hit

MAX_PASSAGE_CHARS = 2000


def _squash(text: str) -> str:
    """Collapse whitespace (incl. non-breaking) so line breaks do not fail a quote."""
    return re.sub(r"\s+", " ", text.replace("\u00a0", " ")).strip()


SYSTEM = (
    "Tu es un assistant de verification d'information sur les medicaments pour "
    "des pharmaciens. Reponds en francais, UNIQUEMENT a partir des passages "
    "fournis. Si les passages ne permettent pas de repondre, refuse. Ne donne "
    "jamais de conseil de traitement ni de diagnostic. Ne cite aucun chiffre "
    "absent des passages. Reponds par un seul objet JSON, sans texte autour: "
    '{"answer": "...", "citations": [{"doc_id": "...", "page": 1, '
    '"quote": "..."}], "refusal": null}. Chaque quote doit etre copiee mot pour '
    "mot d'un passage. Si tu refuses: answer vide et refusal = la raison."
)


def build_prompt(question: str, hits: list[Hit]) -> str:
    parts = [f"Question: {question}", "", "Passages:"]
    for i, h in enumerate(hits, start=1):
        text = h.text[:MAX_PASSAGE_CHARS]
        parts.append(f"[{i}] doc_id={h.doc_id} page={h.page}\n{text}")
    return "\n\n".join(parts)


@dataclass
class ParsedAnswer:
    answer: str = ""
    citations: list[dict] = field(default_factory=list)
    refusal: str | None = None
    error: str | None = None


def parse_answer(raw: str) -> ParsedAnswer:
    """Parse the model output; any problem is reported in `error`, never guessed."""
    text = raw.strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL)
    if fence:
        text = fence.group(1)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return ParsedAnswer(error=f"invalid JSON: {exc.msg}")
    if not isinstance(data, dict):
        return ParsedAnswer(error="JSON is not an object")
    answer = data.get("answer", "")
    citations = data.get("citations", [])
    refusal = data.get("refusal")
    if not isinstance(answer, str) or not isinstance(citations, list):
        return ParsedAnswer(error="wrong field types")
    if refusal is not None and not isinstance(refusal, str):
        return ParsedAnswer(error="wrong refusal type")
    clean = [c for c in citations if isinstance(c, dict)]
    if len(clean) != len(citations):
        return ParsedAnswer(error="a citation is not an object")
    return ParsedAnswer(answer=answer, citations=clean, refusal=refusal)


def check_quotes(parsed: ParsedAnswer, hits: list[Hit]) -> list[str]:
    """Return the problems found; an empty list means every quote is verified.

    A quote must be a substring of a retrieved passage with the same doc_id
    (and the same page when the citation gives one).
    """
    problems: list[str] = []
    if parsed.refusal is None and not parsed.citations:
        problems.append("answer has no citation")
    for c in parsed.citations:
        quote = c.get("quote")
        doc_id = c.get("doc_id")
        if not isinstance(quote, str) or not quote.strip():
            problems.append("citation without quote")
            continue
        ok = any(
            _squash(quote) in _squash(h.text)
            and h.doc_id == doc_id
            and (c.get("page") is None or c.get("page") == h.page)
            for h in hits
        )
        if not ok:
            problems.append(f"quote not found in cited passage: {quote[:60]!r}")
    return problems
