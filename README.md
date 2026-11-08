# Pharmeazor

Drug-safety assistant for pharmacists and health students (M1-IA, Université Constantine 2, module RCR).

The system collects drug documents from several sources, extracts their sections, normalizes drug names, detects contradictions between sources, and answers questions in French with exact citations. Every number in an answer is checked word for word against the cited passage.

**Pharmeazor never prescribes or diagnoses.** Information without a source is never displayed. Test prescriptions are fictional only.

## Team

| Member | Role |
|---|---|
| M1 | Team lead, integrator (repo, schema, storage, orchestrator) |
| M2 | Sources and compliance |
| M3 | Web collectors |
| M4 | Documents and OCR |
| M5 | Data quality, LLM and evaluation |

## Setup

Requires Python 3.11+.

```powershell
git clone https://github.com/sbdev25/pharmeazor.git
cd pharmeazor
git checkout develop
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Then edit `.env` and fill in your own values. **Never commit `.env` and never share your API key.**

## Repository structure
configs/ sources, drug list, drug dictionary
data/ raw documents, converted text, SQLite db (git-ignored contents)
src/pharmeazor/ collect, convert, store, extract, normalize, retrieve, answer, verify, llm, app
eval/ test questions, annotated disagreements, results
docs/ source audit, coverage, contract, report chapters
tests/ pytest tests


## Workflow

- Branches: `main` (demo-ready, tagged weekly), `develop` (integration), `feat/<area>-<topic>`, `fix/<topic>`, `docs/<topic>`.
- One task = one issue = one branch = one PR into `develop`. One approving review is required.
- Commit style: `type(area): message` (for example `feat(collect): add MEDAlgerie scraper`).
- Declare every use of an AI tool in `AI_USAGE.md`.

## Rules

1. Read each source's terms of use and robots.txt **before** any automated collection. If a source forbids it, use it manually or drop it. Never bypass.
2. No secrets in the repo.
3. Only public texts, never personal or confidential data.
4. Preserve the original wording of source texts.

See `PROJECT_CONTEXT.md` for the full project context.