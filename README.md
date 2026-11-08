# Pharmeazor

Evidence-based drug-safety assistant for pharmacists and health students.
Project 2 of the RCR module (M1-IA, Université Constantine 2).

## What it does
Pharmeazor reads drug documents (leaflets, RCPs, interaction tables) from
several sources, cross-checks them, detects when sources disagree, and answers
pharmacist questions in French with exact citations.

- **Collects** documents from multiple sources and keeps their provenance
  (source, URL, collection date, language, authority level)
- **Extracts** sections: indications, contraindications, posology, interactions
- **Normalizes** drug names: brand name, DCI, ATC code, spelling variants
- **Reconciles** sources: on conflict, the most reliable source wins and the
  system says why
- **Answers with evidence**: every claim is cited, every number is checked
  word for word against the cited passage, and the system refuses
  out-of-scope questions

## Core rules
1. The system never prescribes or diagnoses.
2. Information without a source is never displayed. "No interaction found"
   never means "safe".
3. Test data is fictional. No real patient data.

## Scope
30 to 50 common drugs in three classes: analgesics and anti-inflammatories,
common antibiotics, and antihypertensives.

## Tech
Python, SQLite, PyMuPDF, Tesseract, BM25 and multilingual embeddings,
Google Gemini (common free model), Streamlit or Gradio.

## Project status
Week 1 of 4 (internal target). See `PROJECT_CONTEXT.md` for the full plan.

## Setup
    git clone https://github.com/OWNER/pharmeazor.git
    cd pharmeazor
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env             # add your own Gemini key; never commit it

## Team
M1 to M5, Université Constantine 2, Faculté NTIC.

## Contributing
Branch from `develop`, one task per branch, open a pull request with one
review. Commit format: `type(area): message`. Log AI assistance in
`AI_USAGE.md`.
