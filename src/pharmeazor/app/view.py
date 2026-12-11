# src/pharmeazor/app/view.py
"""View model of the web UI: a ChainResult becomes plain data (no Streamlit here).

Rules kept here, not in the page: an answer text exists only when the chain status is
"answered"; a refusal or a block shows its reason, never a fact; "no source found" is
never presented as "no risk"; a lower-trust source (level 3 or 4) is never shown without
a warning. Source name, level, collection date and section come from the passage record
(looked up by passage_id); if it is missing, the view says so and guesses nothing.
Limits: the chain returns one answer text, so there is no separate explanation (b) and no
confidence level; the version of the source document is not in the passage record.
"""

from __future__ import annotations

from collections.abc import Mapping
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
LEVEL_LABEL = {
    1: "niveau 1: validation officielle algérienne (ANPP)",
    2: "niveau 2: nomenclature officielle du ministère",
    3: "niveau 3: référence institutionnelle étrangère",
    4: "niveau 4: site professionnel algérien, non officiel",
}
LEVEL_WARNING = {
    3: "Référence étrangère: complément, ne remplace pas la source algérienne.",
    4: "Source non officielle: à vérifier dans une source officielle.",
}
LIMITS = (
    "Le contrôle des nombres vérifie qu'un nombre figure dans le passage cité, "
    "pas à quoi il se rapporte.",
    "Recherche par mots-clés (BM25) avec détection du médicament et de la catégorie.",
    "Réponses non validées par un pharmacien: vérifier chaque citation dans le passage.",
    "La version du document source n'est affichée que si elle est enregistrée.",
    "Pas d'explication simple (b) ni de niveau de confiance: la chaîne ne les fournit pas.",
    "Aide à la vérification: la décision reste au professionnel de santé.",
)


@dataclass
class SourceView:
    doc_id: str
    page: Any
    quote: str
    passage_text: str
    quote_found: bool
    meta_found: bool = False
    source_name: str = ""
    authority_level: int | None = None
    level_label: str = ""
    level_warning: str = ""
    collected_at: str = ""
    section: str = ""
    source_url: str = ""
    version: str = ""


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


def _level(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _meta_fields(rec: Mapping[str, Any] | None) -> dict[str, Any]:
    if not rec:
        return {}
    level = _level(rec.get("authority_level"))
    return {
        "meta_found": True,
        "source_name": str(rec.get("source_name") or ""),
        "authority_level": level,
        "level_label": LEVEL_LABEL.get(level, "niveau non renseigné"),
        "level_warning": LEVEL_WARNING.get(level, ""),
        "collected_at": str(rec.get("collected_at") or "")[:10],
        "section": str(rec.get("section") or ""),
        "source_url": str(rec.get("source_url") or ""),
        "version": str(rec.get("source_version") or "") or "non enregistrée",
    }


def build_view(
    result: ChainResult,
    hits: list[Any],
    meta: Mapping[str, Mapping[str, Any]] | None = None,
) -> ResultView:
    """hits: objects with passage_id, doc_id, page, text (retriever.search results).

    meta: passage_id -> passage record fields (source_name, authority_level, ...).
    """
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
            rec = (meta or {}).get(shown.passage_id) if shown is not None else None
            sources.append(
                SourceView(
                    doc_id=doc_id,
                    page=c.get("page"),
                    quote=quote,
                    passage_text=shown.text if shown else "",
                    quote_found=match is not None,
                    **_meta_fields(rec),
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
