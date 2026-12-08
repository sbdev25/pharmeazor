# src/pharmeazor/app/main.py
"""Streamlit page. Run from the repo root:
PYTHONPATH=src streamlit run src/pharmeazor/app/main.py

Each new question is one Groq call (free plan limits); cached questions cost nothing.
"""

from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from pharmeazor.answer.chain import run_chain
from pharmeazor.app.view import ResultView, build_view
from pharmeazor.llm.client import GroqClient
from pharmeazor.retrieve.bm25_retriever import Bm25Retriever
from pharmeazor.retrieve.detected import Detector, load_known, load_matcher

DEMO_IDS = ("q03", "q07", "q08", "q14", "q15")  # development questions, cached answers
K = 3


@st.cache_resource
def load_components():
    retriever = Bm25Retriever.from_file("data/cache/passages.jsonl")
    detector = Detector(
        load_matcher("configs/drug_dictionary.csv"), load_known("configs/pilot_set.csv")
    )
    return retriever, detector, GroqClient()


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
    else:
        st.warning(view.reason or "Aucune raison fournie.")
    for note in view.notes:
        st.info(note)
    if view.sources:
        st.markdown("**(c) Sources citées**")
        for s in view.sources:
            with st.expander(f"{s.doc_id}, page {s.page}"):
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
example = st.selectbox(
    "Exemples (jeu de développement, réponses en cache)",
    [""] + demo_questions(),
)
question = st.text_area("Question", value=example).strip()

if st.button("Poser la question") and question:
    try:
        retriever, detector, llm = load_components()
        with st.spinner("Recherche et vérification..."):
            result = run_chain(question, retriever, detector, llm, K)
            hits = (
                retriever.search(question, K, drug=result.drug, category=result.category)
                if result.hits
                else []
            )
    except Exception as exc:  # shown without details: never echo keys or headers
        st.error(f"Échec technique ({type(exc).__name__}). Réessayez ou prévenez l'équipe.")
        st.stop()
    render(build_view(result, hits))
    st.sidebar.write("Appels au modèle:", str(llm.cache.stats()))
