# Pharmeazor

Drug-safety assistant for pharmacists and health students (M1-IA, Universite Constantine 2, module RCR).

The system collects drug documents from several sources, extracts their sections, normalizes drug names, and answers questions in French with exact citations. Every number in an answer is checked word for word against the cited passage, and a rule-based orchestrator can route a question through a small knowledge graph.

**Pharmeazor never prescribes or diagnoses.** Information without a source is never displayed. "No interaction found" is never "safe". Test prescriptions are fictional only.

## Team

| Member | Role |
|---|---|
| M1 | Team lead, integrator (repo, storage, answer chain, orchestrator) |
| M2 | Sources, annotation, disagreement candidates |
| M3 | Retrieval results, Streamlit app |
| M4 | Knowledge graph, OCR measurement |
| M5 | Evaluation, number checker, baselines |

## Setup (Windows PowerShell)

Requires Python 3.11+. **Setup and tests were verified from a fresh clone on 12/12/2026 (Windows, Python 3.11.0): `python -m pip install -r requirements.txt` then `pytest` gave 809 passed, 1 skipped. The steps that need the local corpus (graph, embeddings, app) were not tested from a fresh clone.**

```powershell
git clone https://github.com/sbdev25/pharmeazor.git
cd pharmeazor
git checkout develop
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and fill in your own values: `GROQ_API_KEY` (free Groq key) and `TESSERACT_CMD` (only for OCR). **Never commit `.env` and never share your key.**

In every new terminal:

```powershell
$env:PYTHONPATH = "src"
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
```

Optional, for local embeddings (not listed in `requirements.txt`): `pip install sentence-transformers torch`. The model used in our comparison is `intfloat/multilingual-e5-small`.

## Data is not in Git

Raw documents, the database, the passages file, the drug dictionary, vectors, the graph JSON and a few local lookup files are **git-ignored on purpose**. What is committed: the manifests in `data/manual/` (source, URL, collection date, file name, SHA-256), the configs in `configs/`, and the evaluation files in `eval/`.

A fresh clone therefore has code and tests but **no corpus**. Rebuilding the corpus needs the raw files from the team's private shared folder:

```powershell
python -m pharmeazor.ingest_manual data\manual\manifest_nomenclature.csv
```

The other manifests are used the same way. Rows marked HOLD must not be ingested. Build the passages with `python scripts\build_passages.py DB_PATH OUTPUT_PATH` (two positional arguments, defaults `data/db/pharmeazor.sqlite` and `data/cache/passages.jsonl`). The script has no `--help`, and running it overwrites the output file, so always pass an output path you can lose.

## Run

Tests and checks:

```powershell
pytest -q
ruff check src tests scripts eval
black --check src tests scripts eval
```

Ask one question through the orchestrator (needs the local corpus; a new question makes one live Groq call, repeated questions are served from the cache):

```powershell
python scripts\ask_agent.py --question "Quelle est l'interaction entre ARICLARE et l'atorvastatine ?" --method bm25 --out answer.json
```

The output holds quotes from the sources: keep it out of Git. `--method` is `bm25`, `embeddings` or `hybrid`. The script always loads the graph file.

Rebuild the graph (the two files after `--lookup` and `--ansm` are local-only, not in the repo):

```powershell
python scripts\run_kg_real.py --pilot configs\pilot_set.csv --nomenclature configs\nomenclature.csv --allowlist configs\nomenclature_salt_allowlist.csv --lookup "$HOME\Downloads\doc_lookup.csv" --manifests data\manual --ansm "$HOME\Downloads\interactions_ansm.csv" --out data\cache\graph.json
```

Web app (trace panel, search method choice, optional graph):

```powershell
streamlit run src\pharmeazor\app\main.py
```

Other scripts are in `scripts/`; use `--help` on each. Examples: `run_all_questions.py`, `compare_local.py`, `search_compare.py`, `kg_query.py`, `kg_report.py`.

## Repository structure
configs/ drug list, pilot set, nomenclature, name dictionary
data/ raw documents, text, database, caches (contents git-ignored); manual/ holds committed manifests
src/pharmeazor/ collect, convert, store, extract, normalize, retrieve, answer, verify, kg, llm, app
eval/ test questions, disagreement log, results
docs/ source audit, evidence, coverage, graph queries, retrieval results, end-to-end example
scripts/ command-line tools
tests/ pytest tests


`src/pharmeazor/retrieve` and `src/pharmeazor/normalize` are frozen for the final evaluation.

## Limits we state openly

- Every result is "X of n on <set type>" (development, held-out, oracle-assisted, realistic). Our sets are small. On the development set (n=21) the retrieval methods differ by 2 to 4 questions, which does not show that one is better. See `docs/retrieval_embeddings.md`.
- The held-out question set was AI-drafted and reviewed; it is not independent. The second question set (q44-q63) is not independent either and is not rerun as held-out.
- Oracle filters (drug or category taken from the annotation) are not realistic results.
- Disagreements between sources: 0 confirmed, 6 candidates, recorded as notes only.
- The number checker fails closed but does not check what a number refers to, and it can over-block (for example "10 pour cent" versus "10 %").
- The orchestrator is rule-based: fixed rules choose the route, the model does not choose tools. The graph covers the 10 pilot drugs and holds brand, document and interaction links only. Its benefit is not measured.
- Answers were read by hand with AI help and are **not pharmacist-validated**.
- Corpus: 37 documents. Several pilot drugs have fewer than 3 useful sources. See `docs/` for the coverage tables.
- OCR was measured on 2 of 3 typed pages (provisional); the third page is excluded with its reason in `docs/`.

## Workflow

- Branches: `main` (demo-ready, tagged weekly), `develop` (integration), `feat/<area>-<topic>`, `fix/<topic>`, `docs/<topic>`.
- One task = one branch = one PR into `develop`, merged with "Merge pull request". One approving review is required.
- Commit style: `type(area): message`.
- Declare every use of an AI tool in `AI_USAGE.md` (add rows with `scripts\add_ai_usage_row.py`; do not edit the file by hand).

## Rules

1. Read each source's terms of use and robots.txt **before** any automated collection. If a source forbids it, use it manually or drop it. Never bypass.
2. No secrets in the repo.
3. Only public texts, never personal or confidential data.
4. Preserve the original wording of source texts.
5. No drug fact without a source.
