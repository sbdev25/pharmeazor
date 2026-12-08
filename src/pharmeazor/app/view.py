# src/pharmeazor/app/view.py
"""View model of the web UI: a ChainResult becomes plain data (no Streamlit here).

Rules kept here, not in the page: an answer text exists only when the chain status is
"answered"; a refusal or a block shows its reason, never a fact; "no source found" is
never presented as "no risk". Limit: the chain returns one answer text, so there is no
separate explanation (b) and no confidence level; source level, date and version are not
in ChainResult and are not shown yet.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pharmeazor.answer.chain import ChainResult
from pharmeazor.answer.parse import _squash

STATUS_TITLE = {
    "answered": "Réponse sourcée",
    "refused": "Pas de réponse (refus)",
    "blocked": "Réponse bloquée par une vérification",
}
NO_SOURCE_NOTE = "Aucune source trouvée: cela ne veut pas dire qu'il n'y a pas de risque."
LIMITS = (
    "Le contrôle des nombres vérifie qu'un nombre figure dans le passage cité, "
    "pas à quoi il se rapporte.",
    "Recherche par mots-clés (BM25) avec détection du médicament et de la catégorie.",
    "Réponses non validées par un pharmacien: vérifier chaque citation dans le passage.",
    "Aide à la vérification: la décision reste au professionnel de santé.",
)


@dataclass
class SourceView:
    doc_id: str
    page: Any
    quote: str
    passage_text: str
    quote_found: bool


@dataclass
class ResultView:
    status: str
    title: str
    answer: str
    reason: str
    notes: list[str]
    sources: list[SourceView]
    number_badge: str
    cached: bool | None
    drug: str | None
    category: str | None
    limits: tuple[str, ...] = LIMITS


def build_view(result: ChainResult, hits: list[Any]) -> ResultView:
    """hits: objects with passage_id, doc_id, page, text (retriever.search results)."""
    answered = result.status == "answered"
    by_id = {h.passage_id: h for h in hits}
    used = [by_id[i] for i in result.hits if i in by_id]

    sources: list[SourceView] = []
    if answered:
        for c in result.citations:
            quote = c.get("quote", "")
            doc_id = c.get("doc_id", "")
            match = next(
                (h for h in used if h.doc_id == doc_id and _squash(quote) in _squash(h.text)),
                None,
            )
            shown = match or next((h for h in used if h.doc_id == doc_id), None)
            sources.append(
                SourceView(
                    doc_id=doc_id,
                    page=c.get("page"),
                    quote=quote,
                    passage_text=shown.text if shown else "",
                    quote_found=match is not None,
                )
            )

    notes: list[str] = []
    if result.status == "refused" and not result.hits and result.category != "out_of_scope":
        notes.append(NO_SOURCE_NOTE)
    if result.hits and len(used) != len(result.hits):
        notes.append("Certains passages utilisés n'ont pas pu être réaffichés.")

    if answered:
        badge = "Aucun nombre non vérifié dans les passages cités."
    elif result.unsupported_numbers:
        badge = "Nombres non retrouvés dans les passages cités: " + ", ".join(
            result.unsupported_numbers
        )
    else:
        badge = ""

    return ResultView(
        status=result.status,
        title=STATUS_TITLE.get(result.status, result.status),
        answer=result.answer if answered else "",
        reason=result.reason,
        notes=notes,
        sources=sources,
        number_badge=badge,
        cached=result.cached,
        drug=result.drug,
        category=result.category,
    )
