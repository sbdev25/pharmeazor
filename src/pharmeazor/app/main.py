# src/pharmeazor/app/main.py
"""Streamlit page. Run from the repo root:
PYTHONPATH=src streamlit run src/pharmeazor/app/main.py

Each new question is one Groq call (free plan limits); cached questions cost nothing.
"""

from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from pharmeazor.answer.agent import run_agent
from pharmeazor.answer.base_retriever import METHODS, build_base
from pharmeazor.answer.chain import run_chain
from pharmeazor.answer.llm_only import ask_model_alone
from pharmeazor.app.trace_hits import trace_hits
from pharmeazor.app.trace_view import trace_lines
from pharmeazor.app.view import ResultView, build_view
from pharmeazor.kg.store import GraphStore
from pharmeazor.llm.client import GroqClient
from pharmeazor.retrieve.bm25 import load_passages
from pharmeazor.retrieve.detected import Detector, load_known, load_matcher

PASSAGES = "data/cache/passages.jsonl"
META_FIELDS = (
    "source_name",
    "authority_level",
    "collected_at",
    "section",
    "source_url",
    "source_version",
)
DEMO_IDS = (
    "q03",
    "q09",
    "q25",
    "q15",
)  # 3 pass the checks, q15 is blocked (see docs/demo_examples.md)
GRAPH = "data/cache/graph.json"
K = 3


@st.cache_resource
def load_components():
    detector = Detector(
        load_matcher("configs/drug_dictionary.csv"), load_known("configs/pilot_set.csv")
    )
    return detector, GroqClient()


@st.cache_resource
def load_retriever(method: str):
    return build_base(method, PASSAGES)


@st.cache_resource
def load_graph():
    return GraphStore.from_json(GRAPH), load_passages(PASSAGES)


@st.cache_resource
def load_passage_meta() -> dict[str, dict]:
    """passage_id -> source fields (no passage text kept here)."""
    meta: dict[str, dict] = {}
    with open(PASSAGES, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rec = json.loads(line)
                meta[rec["passage_id"]] = {k: rec.get(k) for k in META_FIELDS}
    return meta


@st.cache_data
def demo_questions() -> list[str]:
    path = Path("eval/questions.jsonl")
    out: list[str] = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                q = json.loads(line)
                if q["id"] in DEMO_IDS:
                    out.append(q["question"])
    return out


def render(view: ResultView) -> None:
    st.subheader(view.title)
    st.caption(
        f"Médicament détecté: {view.drug or 'aucun'} | catégorie: {view.category or 'aucune'} "
        f"| réponse en cache: {view.cached}"
    )
    if view.status == "answered":
        st.markdown("**(a) Réponse**")
        st.success(view.answer)
        st.caption("(b) Explication simple: non fournie par la chaîne (limite connue).")
    else:
        st.warning(view.reason or "Aucune raison fournie.")
    for note in view.notes:
        st.info(note)
    if view.sources:
        st.markdown("**(c) Sources citées**")
        for s in view.sources:
            with st.expander(f"{s.doc_id}, page {s.page}"):
                if s.meta_found:
                    when = s.collected_at or "date inconnue"
                    section = s.section or "non renseignée"
                    st.write(f"Source: {s.source_name} | {s.level_label}")
                    st.write(f"Collecté le: {when} | section: {section} | version: {s.version}")
                    if s.source_url:
                        st.write(f"URL: {s.source_url}")
                    if s.level_warning:
                        st.warning(s.level_warning)
                else:
                    st.write("Métadonnées de la source introuvables.")
                st.write("Citation (mot pour mot):")
                st.code(s.quote, language=None)
                found = "oui" if s.quote_found else "NON"
                st.write(f"Citation retrouvée dans le passage: {found}")
                st.write("Passage complet:")
                st.text(s.passage_text)
    if view.number_badge:
        st.caption(view.number_badge)
    with st.expander("(d) Limites"):
        for limit in view.limits:
            st.write("- " + limit)


st.set_page_config(page_title="Pharmeazor", page_icon="💊")
st.title("Pharmeazor")
st.caption(
    "Aide à la vérification d'informations sur les médicaments. "
    "Ne prescrit pas et ne diagnostique pas."
)
with st.expander("Résultats d'évaluation (limites incluses)"):
    summary = Path("docs/evaluation_summary.md")
    if summary.exists():
        st.markdown(summary.read_text(encoding="utf-8"))
    else:
        st.info("Résumé introuvable : docs/evaluation_summary.md")
example = st.selectbox(
    "Exemples (jeu de développement, réponses en cache)",
    [""] + demo_questions(),
)
question = st.text_area("Question", value=example).strip()
method = st.sidebar.selectbox("Recherche", METHODS)
compare = st.sidebar.checkbox("Comparer avec le modèle seul (1 appel de plus)")
use_graph = st.sidebar.checkbox("Utiliser le graphe (règles et outils)")

if st.button("Poser la question") and question:
    try:
        detector, llm = load_components()
        retriever = load_retriever(method)
        meta = load_passage_meta()
        with st.spinner("Recherche et vérification..."):
            if use_graph:
                store, passages = load_graph()
                result, _ = run_agent(question, retriever, passages, detector, llm, store, K)
                hits = trace_hits(result.trace, {p["passage_id"]: p for p in passages})
            else:
                result = run_chain(question, retriever, detector, llm, K)
                hits = (
                    retriever.search(question, K, drug=result.drug, category=result.category)
                    if result.hits
                    else []
                )
    except Exception as exc:  # shown without details: never echo keys or headers
        st.error(f"Échec technique ({type(exc).__name__}). Réessayez ou prévenez l'équipe.")
        st.stop()
    render(build_view(result, hits, meta))
    with st.expander("Trace (etapes, documents, regles)", expanded=True):
        st.text("\n".join(trace_lines(result.trace)))
    if compare:
        try:
            alone = ask_model_alone(question, llm)
        except Exception as exc:  # shown without details
            st.error(f"Modèle seul : échec technique ({type(exc).__name__}).")
        else:
            st.subheader("Comparaison : modèle seul, sans sources")
            st.warning(
                "Réponse du modèle seul : aucune source, aucune vérification des "
                "citations ni des nombres. Ne pas la lire comme une information vérifiée."
            )
            st.write(alone["answer"])
            st.caption(f"réponse en cache: {alone['cached']}")
    st.sidebar.write("Appels au modèle:", str(llm.cache.stats()))
