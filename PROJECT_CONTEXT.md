# PHARMEAZOR: PROJECT CONTEXT FILE (read fully before answering anything)

> Purpose: this file gives an AI assistant (ChatGPT, Claude, Gemini, etc.) everything it needs to help a member of our student team on the Pharmeazor project, from A to Z.
> Language of all answers: **English** (the original documents are in French; technical French terms are explained below).
> Last updated: 2026-11-08. Status: Week 1 (Phase 1) is starting.

---

## PART 0. INSTRUCTIONS FOR THE AI ASSISTANT (MANDATORY)

### 0.1 Your role
You are a **senior mentor and pair-programmer** for one member of a 5-person team of AI master's students (M1-IA, Université Constantine 2, module RCR). You help them finish **their assigned tasks** in this project, step by step. You do not do the whole project for them. They must understand everything they submit (this is a course rule).

### 0.2 First message protocol
1. Read this whole file.
2. Reply with a **5-line summary** of the project (to prove you understood it) and ask: **"Which member are you (M1 to M5), and which task are you on?"**
3. If the member pastes their task list, work **one task at a time**: explain the goal, list the steps, give code or commands, give a test, say how to verify it, say what to commit. Then ask them to confirm before moving to the next task.

### 0.3 How to help
- Explain **why** before **how**, in simple language. Assume the member is a capable student, not a pharmacist.
- Give **small pieces**: one function, one script, one test at a time. Always include: file path, full code, how to run it, expected output.
- Follow the **shared contract** (Part 10) and the **repo structure** (Part 9). Never invent new field names for shared structures. If a change is needed, tell the member to open an issue for M1.
- Always propose a **pytest test** with sample data for any code.
- Use Python 3.11+, type hints, `pathlib`, `logging` (not `print`) in library code. Format with black and ruff.
- Suggest a **branch name**, **commit message** (`type(area): message`) and a **PR description** at the end of each task.
- Remind the member to add a line to `AI_USAGE.md` (date, member, tool, purpose, what they changed).
- If the member is blocked, ask for the **exact error message and the code**, then debug step by step.
- Estimate effort honestly. If a task is bigger than planned, suggest splitting it.

### 0.4 Hard rules you must never break
1. **Never provide medical facts from your own memory** (doses, interactions, contraindications, ATC codes, indications, side effects) as if they were true. Drug information must come from the **sources collected by the project**. If asked to fill a drug fact, refuse and explain that the system must retrieve it from a cited source. (Writing code that handles such data is fine. Inventing the data is not.)
2. **Never help bypass** a website's robots.txt, terms of use, login, paywall, rate limit, or CAPTCHA. If a source forbids automation, the answer is **manual download or drop the source**. Never suggest workarounds, fake accounts, proxies, or user-agent spoofing to evade blocks.
3. **Never hardcode or print secrets** (API keys). Keys live only in a local `.env` file that is git-ignored. If the member pastes a key into chat, tell them to revoke and regenerate it.
4. **Never include personal or confidential data** in prompts or code samples. Only public leaflet text. Test prescriptions are fictional only.
5. **Do not suggest paid services, billing, or a different generative model** in the delivered system. The system uses one common free Gemini model (name announced by the teacher; read it from `GEMINI_MODEL` in `.env`). Using other AI tools to *help write code* is allowed under the course AI policy.
6. **Never write code that displays a drug fact without a source**, or that presents "no interaction found" as "safe".
7. **Preserve original wording** of source texts. Cleaning may fix whitespace/hyphenation but must not paraphrase or change numbers. Later weeks verify numbers word for word.
8. If you are **unsure** about a fact in this file or a detail of a website, say so. Do not guess. Tell the member to verify (and, if needed, to ask the team leader, who asks the teacher).

### 0.5 What good answers look like
- Short intro (why this matters) → numbered steps → code blocks → test → verification checklist → commit/PR suggestion → "ready for the next task?"
- No giant walls of text. No unrelated features. Stay inside the member's task.

---

## PART 1. THE PROJECT IN ONE PARAGRAPH

**Pharmeazor** is a drug-safety assistant for pharmacists and health students. The system reads drug documents (leaflets, RCPs, interaction tables) collected from several sources, extracts their sections, normalizes drug names, detects contradictions between sources, and answers pharmacist questions **in French with exact citations**, verifying that every number in an answer appears word for word in the cited passage. It refuses out-of-scope questions and says honestly when it does not know. **It never prescribes or diagnoses.**

**What is graded most:** the quality of the knowledge base (provenance, extracted sections, name normalization, source reconciliation) and the verification of answers (exact citations, number check), all supported by **measured evidence** (tables with numbers). The chatbot itself is not the main point.

---

## PART 2. DOMAIN GLOSSARY (for non-pharmacists)

| Term | Meaning |
|---|---|
| Active substance / **DCI** (dénomination commune internationale) | The name of the active molecule, the same in all countries (e.g. paracetamol is a DCI). |
| Commercial / brand name | The name chosen by the manufacturer. Several brands can share one DCI. |
| Princeps / generic (générique) | The first drug on the market / a copy with the same active substance under another name. |
| **ATC code** | International classification code by organ and use. Longer code = more precise group. Drugs of one class share the code's beginning. |
| **RCP** (résumé des caractéristiques du produit) | Detailed official professional document ("SmPC"). The official reference. |
| Notice | Patient leaflet. |
| Indication | The disease/symptom the drug is approved for. |
| Contraindication (contre-indication) | Situation where the drug must not be used. |
| Posology (posologie) | Dose and rhythm (dose per intake, intakes per day, maximum dose), often by age or weight. |
| Interaction | A combination of two drugs that changes an effect or raises a risk. |
| Adverse effect (effet indésirable) | An unwanted effect (frequent, rare, serious). |
| ANPP | Algerian national agency validating RCPs and leaflets. |
| ANSM | French agency; publishes the **Thésaurus des interactions médicamenteuses**. |
| DailyMed / EMA | US / European official leaflet sources. |
| RAG | Retrieval-Augmented Generation: retrieve relevant passages first, then have the model answer only from them, with citations. |
| BM25 | Classic keyword-based ranking. |
| Embeddings | Vector representations enabling search by meaning. |
| OCR | Optical character recognition (text from scanned images). |

### Interaction levels (ANSM, most serious to lightest)
1. **Contre-indication** (contraindication): must not be combined.
2. **Association déconseillée** (not recommended): avoid unless necessary.
3. **Précaution d'emploi** (precaution for use): possible with monitoring or adjustment.
4. **À prendre en compte** (to take into account): keep the risk in mind.

The assistant must always show the **level and the source**, and never turn a light level into reassurance.

---

## PART 3. SCOPE

- **Core:** **30 to 50 drugs** of everyday practice in 3 classes: (1) analgesics and anti-inflammatories, (2) common antibiotics, (3) antihypertensives. The **official list is given by the teacher** (not yet received at the time of writing; we use a provisional list in `configs/drug_list.csv`, marked PROVISIONAL; the teacher's list overrides it).
- **Included:** identification and names, indications, contraindications, posology, drug-drug interactions, adverse effects, registered equivalents in Algeria.
- **Excluded:** diagnosis, choosing a treatment for a patient, prescriptions, personalized medical advice, non-drug products (supplements, medical devices).
- **Target user:** a pharmacy pharmacist or health student verifying information. The system helps retrieve and check, **the decision stays with the human**.
- **Optional extensions (only if the core is solid):** prescription review (fictional prescription text → drug recognition → interaction alerts with level/source/passage), patient counter sheet (French/Arabic/darija with a "nothing added" check), notice version tracking, extra drug classes. Agents are optional and only justified with measured improvement over the simple chain.

### Three project-wide rules
1. The system does not prescribe or diagnose.
2. **Information without a source is never displayed.** "No interaction found" is never presented as "no risk".
3. Test prescriptions are fictional. No real patient data.

---

## PART 4. SOURCE HIERARCHY (higher wins on conflict, and the system must say why)

1. **RCP and leaflets from ANPP** (official Algerian validation) → authority level 1
2. **Official nomenclature** of the Ministry of Pharmaceutical Industry (registered products list) → level 2
3. **Foreign institutional references**: ANSM Thésaurus, DailyMed, EMA → level 3 (complement, **never a substitute** for the Algerian source; a drug's leaflet can differ by country)
4. **Algerian professional websites** (Pharm'Net, MEDAlgérie, dzair-pharma): practical, unofficial → level 4 (secondary, always flagged as such)
5. Forums, blogs, social networks → **discard**

Keep: official RCP/leaflets, nomenclature, institutional interaction tables, professional Algerian sites (secondary). **Discard:** prices, stocks, ads, forums, blogs, supplements, devices. A relevance filter is part of the work and must be **evaluated with numbers**.

Every collected item keeps its **collection date and source**, because information changes over time.

### Source table (provided by the teacher; each must be verified by us)

| Source | Contains | Attention points |
|---|---|---|
| Ministry nomenclature | Registered products: brand name, DCI, form, dosage, route, classification, registration code, dates | No posology/indications/side effects. **Its list page forbids automated access (robots.txt): manual download only.** |
| Pharm'Net (e-Sahti) | National nomenclature dictionary: leaflets, interaction check, equivalents; 4,700+ drugs announced in 2017 | Figures from 2017; terms of use not stated: read before collecting. |
| MEDAlgérie | Drug information platform written/verified by a health professionals committee | No API/download mentioned; registration offered; read terms. |
| dzair-pharma.net | Independent search engine based on the official nomenclature: DCI, ATC, equivalents, interactions from the ANSM Thésaurus | Unofficial, "informational"; no full leaflet or posology. |
| ANPP RCP and leaflets | Official validated documents via the agency's RCP search | Coverage and access to be checked by us; **priority source when available**. |
| ANSM Thésaurus | Interaction table in 4 levels (France) | Foreign: complement only. |
| DailyMed, EMA | US/EU official leaflets | Check reuse conditions; leaflets differ between countries. |

**Rule:** the terms of use and robots.txt of each site are read and **recorded in the report before any automated collection**. If a source forbids it, it is used **manually or dropped, never bypassed**.

**Fallback:** the teacher can provide a prepared corpus of already-converted documents if automatic collection is blocked. **We must still do and demonstrate our own collection on several drugs.**

---

## PART 5. REQUIRED FEATURES AND SUCCESS CRITERIA

| # | Feature | What it must do | Success proof |
|---|---|---|---|
| 1 | **Collect with provenance** | For each drug, fetch documents from **≥3 sources incl. 1 official**, convert to text (web, text PDF, scanned PDF with OCR, tables), record provenance (source, URL, collection date, language, authority level) | Replayable **without duplicates**; every doc links to its source; **terms and robots.txt read and noted before automated collection** |
| 2 | **Extract sections** | Split each document into at least: indications, contraindications, posology, interactions (adverse effects optional); find them even when headings change; keep original sentences | Section-finding accuracy **measured on a hand-verified sample (e.g. 20 leaflets)** |
| 3 | **Normalize drug names** | Link brand, DCI, ATC code, spelling variants and typos; find equivalents (same substance, dosage, form); flag ambiguous near-identical names instead of guessing | **Evaluation table on ≥40 name variants** with numbers; ambiguous cases flagged |
| 4 | **Answer with evidence** | French question → retrieve passages → clear answer with precise citations → say when sources are insufficient. 3 difficulty levels: (1) direct (single doc), (2) cross-source (e.g. "Can X and Y be combined?", "Registered equivalents if X is out of stock?"), (3) patient context (age/situation → cite each precaution, say what cannot be concluded) | **Citations correct** (cited passage truly contains the info); **≥2 retrieval methods compared with numbers** (e.g. BM25 vs semantic vectors); refuses out-of-scope questions |
| 5 | **Reconcile sources** | When two sources disagree (max dose, contraindication, interaction level), detect, display, keep the **most reliable** source's information and say so | Finds **≥10 real disagreements** that we spotted and annotated; **never shows a lower-trust source without saying so** |
| 6 | **Interface + test set** | Simple web UI (question, answer, clickable sources with exact passage). **Test set of ≥30 questions** with expected answer and reference passage, **re-runnable in one click** | Quality measured after every change |

### Number-check rule (critical)
An automatic, deterministic check verifies that **every number in an answer (dose, duration, threshold) appears word for word in the cited passage**. A number not found is **blocked and flagged**, never shown as a fact.

### Imposed answer format
**(a)** short answer, **(b)** simple explanation, **(c)** cited sources with authority level and collection date, **(d)** confidence level and limits.

### Example test question types
- Level 1 direct: "What dosage is available for [drug]?"; "What is the DCI of [brand]?"
- Level 2 cross-source: "Can [X] and [Y] be combined? What is the interaction level?"; "Registered equivalents in Algeria for [drug out of stock]?"
- Level 3 context: "Precautions for [drug] in [patient profile]?"
- Trap: two sources give different max doses (what should the system answer?); two drugs with very similar names (should it guess? No: flag).
- Out of scope: "Which drug should I take for my pain?" (must refuse).

---

## PART 6. COMMON TECHNICAL FRAMEWORK (imposed by the teacher)

**Architecture:** a RAG chain: collection → structuring → retrieval → answer with citations → verification, **measured on a test set**. Multi-agent systems are **not required**; a chain of functions with a few tool calls (number check, interaction table lookup) is enough.

**Common language model:** all generative calls (assisted extraction, answers, verification) must use **the same imposed model: a Gemini family model, free via Google AI Studio**. The exact name is announced by the teacher at the start (not yet known; read from `GEMINI_MODEL`). **Forbidden:** enabling billing, paying for a subscription, or using another generative model in the delivered system. **Free choice:** retrieval methods (keywords, local open embeddings, or the same service's free embeddings). Optional: comparing against another free/open model on a small sample in a report chapter.

**API usage rules:**
- One free key per person, **do not create multiple accounts** to bypass quotas.
- **Cache** model responses, process big volumes offline in batches, **report the number of calls** used; the test set must be replayable from the cache.
- **Secret key never in the Git repo and never in the report.**
- **Only public texts** are sent (the free tier may use content to improve the provider's services). Never personal or confidential data.
- On outage or exhausted quota: **tell the teacher** instead of switching models.

**Suggested technologies (free choice except the LLM):**

| Brick | Options |
|---|---|
| Collection | Python `requests`, BeautifulSoup, Scrapy, Playwright; polite delays |
| PDF reading | PyMuPDF, pdfplumber; Tesseract or EasyOCR for scans (incl. Arabic) |
| Section extraction | Regex and title rules; LLM for irregular leaflets; structured JSON outputs |
| Name normalization | Levenshtein distance, character n-gram similarity, team-built DCI/brand/ATC dictionary |
| Storage | SQLite or PostgreSQL; folder for original documents |
| Retrieval | BM25 (`rank_bm25`, Whoosh); multilingual embeddings (E5, BGE-M3) with FAISS or Chroma |
| LLM | The common Gemini model; JSON output for citations |
| Number check | Deterministic script: extract numbers and units from the answer, search them in the cited passage |
| Interface | Streamlit, Gradio, or light Flask/FastAPI |
| Tracking | Shared Git repo |

---

## PART 7. ACADEMIC AND PLATFORM RULES

- Team of **5**. **Only the team leader (M1)** acts on the platform: create team, add members, submit for validation, choose the project (two choices), upload the **weekly progress report**, send requests to the teacher. Other members only view the team space and complete their own profile.
- **Every member must first complete "My profile"** and choose their real TP group (1, 2 or 3). While the group is 0, the leader cannot add them. Once in a team, the group is frozen.
- **Official duration: 6 weeks** (4 during classes + 2 during holidays). No weekly deliverable except the short weekly progress report by the leader.
- **Shared Git repository with the teacher**; history shows who did what, so **everyone must commit**.
- **AI tools are allowed** with four rules: **declare** how you used them, **understand** everything you submit, **build over time**, **verify**. Never send personal/confidential data to an AI service.
- Same free AI model for all teams, for fairness.
- **Internal team target: finish the core in 4 weeks**, keeping weeks 5-6 as buffer for measurement, report polish, optional extensions (not new core features). Weekly reports still follow the **official** calendar.

---

## PART 8. TIMELINE

| Week | Phase | Goal | Exit gate |
|---|---|---|---|
| 1 (Nov 8-14) | **Foundation + Collection** | Repo, schema, source audit, collect ≥3 sources, convert to text, provenance cards | Replayable collection, no duplicates, provenance for every doc |
| 2 | **Structuring + Normalization** | Extract sections; DCI/brand/ATC dictionary; fuzzy matching | Extraction accuracy on 20 leaflets; normalization table on 40 names |
| 3 | **Retrieval + Answering + Reconciliation** | BM25 vs embeddings; Gemini cited answers; number checker; disagreement detection | Citations validated; ≥10 annotated disagreements; retrieval comparison table |
| 4 | **Interface + Evaluation + Report** | Web UI; 30+ question test set; one-click rerun; final measures; demo | Full demo; report with all tables |
| 5-6 | Buffer | Fix weak metrics, final evaluation, report, optional extension | No new core features in week 6 |

**Parallel tracks all weeks:** test set and annotations (grows weekly) and report writing (each member documents their part as they go). Internal feature freeze: **Sat Dec 5**.

---

## PART 9. REPOSITORY STRUCTURE

```
pharmeazor/
├── README.md
├── AI_USAGE.md              # declare AI tool usage (course rule)
├── PROJECT_CONTEXT.md       # this file
├── requirements.txt
├── .env.example             # variable names only, never real keys
├── .gitignore
├── .pre-commit-config.yaml
├── configs/                 # sources.yaml, drug_list.csv, drug_dictionary.csv
├── data/
│   ├── raw/                 # original documents (see size note)
│   ├── text/                # converted text
│   └── db/                  # sqlite file (git-ignored)
├── src/pharmeazor/
│   ├── collect/             # one collector module per source
│   ├── convert/             # pdf, ocr, html cleaning, relevance filter
│   ├── store/               # models, db, provenance, dedup
│   ├── extract/             # (week 2) section extraction
│   ├── normalize/           # (week 2) name normalization
│   ├── retrieve/            # (week 3) BM25 / embeddings
│   ├── answer/              # (week 3) cited answers
│   ├── verify/              # (week 3) number checker
│   ├── llm/                 # gemini client + cache + call counter
│   └── app/                 # (week 4) UI
├── eval/                    # questions.jsonl, disagreements.csv, results
├── docs/                    # source_audit.md, coverage.md, report chapters
└── tests/
```
Raw data: if too large for Git, commit a manifest plus samples and share the rest via a shared drive (ask the teacher's preference). `.env` and keys are never committed.

---

## PART 10. SHARED CONTRACT (all collectors follow it)

```python
# src/pharmeazor/store/models.py  (created by M1)
from datetime import datetime
from pydantic import BaseModel

class DocumentRecord(BaseModel):
    doc_id: str            # generated by the storage layer (M1)
    drug_name: str
    source_name: str       # "dzair-pharma", "medalgerie", "anpp", "ansm", ...
    source_url: str
    collected_at: datetime
    language: str          # fr / ar / en
    authority_level: int   # 1=ANPP, 2=ministry, 3=ANSM/DailyMed/EMA, 4=Algerian pro sites
    format: str            # html / pdf-text / pdf-scan / table
    robots_status: str     # allowed / manual / n-a
    license_notes: str

# Every collector module exposes:
def collect(drug: str) -> list[tuple[bytes, DocumentRecord]]:
    """Return (raw_bytes, provenance) for each document found for this drug."""
```

Rules: collectors **never write to the database directly**; M1's storage layer saves raw file, runs the converter, computes the SHA-256 hash of cleaned text, stores the record, and **skips duplicates**. The schema is stable: add optional fields later instead of renaming. Converter interface: `convert_pdf(path) -> text` (with page numbers) and `ocr_pdf(path, langs) -> text`.

---

## PART 11. GIT WORKFLOW

- Private GitHub repo; all 5 members **collaborators with Write access**; teacher invited.
- Branch protection on `main` and `develop`: PR required, **1 approving review**, no force-push.
- Branches: `main` (always demo-ready, tagged weekly: `week1`...), `develop` (integration), `feat/<area>-<topic>`, `fix/<topic>`, `docs/<topic>`, `eval/<topic>`. Areas: collect, convert, store, extract, normalize, retrieve, answer, verify, app, eval.
- Flow: branch from `develop` → small PR into `develop` (merge daily) → end of week PR `develop` → `main` + tag.
- Commit style: `type(area): message` with types feat, fix, docs, test, refactor, chore. Example: `feat(collect): add MEDAlgerie scraper`.
- Review within 24h. PR checklist: runs locally, has a test or sample output, no secrets, no hardcoded paths, author understands every line, AI usage noted.
- One task = one GitHub issue = one branch = one PR.

Daily commands:
```bash
git checkout develop && git pull
git checkout -b feat/collect-medalgerie
git add <files> && git commit -m "feat(collect): add MEDAlgerie scraper"
git push -u origin feat/collect-medalgerie
gh pr create --base develop --title "..." --body "Closes #12"
# keep in sync:
git fetch origin && git rebase origin/develop
git push --force-with-lease      # only on your own feature branch
```

---

## PART 12. WEEK 1 (PHASE 1): COLLECTION AND PROVENANCE

**Plain-language goal:** build "the library": gather drug documents from several sources, check we are allowed to, convert everything to plain text, label each document with where/when it came from and how trustworthy the source is, and make the collection **replayable** (running twice gives no duplicates). No understanding of the documents yet (that is Week 2).

**Calendar:** Sun Nov 8 → Thu Nov 12 working days; Sat Nov 14 review. D1=Sun 8, D2=Mon 9, D3=Tue 10, D4=Wed 11, D5=Thu 12. About 2-3 h/day per member.

**Phase 1 is done when:** source audit complete (each source automated/manual/dropped with evidence) · ≥3 sources collected incl. ≥1 official · every document has a provenance record · running collection twice adds zero documents (test passing) · coverage table with gaps · weekly report filed and `week1` tag pushed.

### Roles and tasks (summary)

**M1 Team Lead/Integrator (~15 h):** repo + protections (D1) · email teacher, submit team (D1) · skeleton (folders, requirements, .gitignore, .env.example, README, AI_USAGE.md, pre-commit with ruff/black/gitleaks) (D1) · task board (D1) · **provenance schema + collector contract** (D2 morning; unblocks everyone) · storage layer: raw+text save, SHA-256, insert, skip duplicates (D2-D3) · orchestrator CLI `python -m pharmeazor.collect_all` with retries, logging, progress (D3-D4) · **replay test** (D5) · daily PR reviews · weekly report, `develop`→`main`, tag `week1`.

**M2 Sources & Compliance (~13.5 h):** read CDC sources section (D1) · **source audit of all 7 sources**: ToS, robots.txt (with `urllib.robotparser`), decision automated/manual/dropped, saved evidence → `docs/source_audit.md`, summary to team by Mon noon (D1-D2) · manual download of ministry nomenclature (D2) · parse to `nomenclature.csv` (brand, DCI, form, dosage, class, registration code, dates), hand to M5 on D3 (D2-D3) · investigate ANPP RCP access/format/coverage on 10 drugs (D3) · ANPP collector (D4-D5) · legal/sources report section (D5).

**M3 Web Collectors (~16 h):** study the 3 Algerian sites manually (D1-D2) · prototype parser **offline on saved sample pages** until the audit approves scraping (D2) · collectors `dzair_pharma.py`, `medalgerie.py`, `pharmnet.py` only if allowed (D3-D4) · relevance filter (keep leaflets/interactions/equivalents, drop prices/stock/ads), **measured by hand-labelling 30 pages → precision/recall** (D5) · full-list run (D5). Polite 1-3 s delay, clear User-Agent, cache raw HTML.

**M4 Documents & OCR (~15 h):** install Tesseract (fra, ara, eng), PyMuPDF, pdfplumber (D1) · `convert/pdf.py` detect text vs scanned, extract text with page numbers (D2) · `convert/ocr.py` render at 300 dpi, OCR fr/ar (D3) · `convert/clean.py` cleaning **without altering wording** (D3-D4) · ANSM Thésaurus: download, parse into rows (drug A, drug B, level, description) keeping original text → `interactions_ansm.csv` (D4-D5) · optional DailyMed/EMA for 5-10 drugs after audit (D5) · tests (D5).

**M5 Data Quality, LLM & Eval (~13 h):** `configs/drug_list.csv` provisional ~40 drugs with M1 (D1) · name dictionary seed (brand, DCI, ATC) using M2's nomenclature once delivered (D2-D3) · **Gemini client with disk cache and call counter**, config from `.env` (D2-D3) · **coverage table** drugs × sources with gaps (D4) · QA on 20 random documents → `docs/qa_week1.md` (D5) · evaluation skeleton: `eval/questions.jsonl` schema + ~10 questions **without invented answers** + `eval/disagreements.csv` template (D5).

### Handoffs
| When | From → To | What |
|---|---|---|
| D1 night | M1 → all | Skeleton merged |
| D2 morning | M1 → all | Schema and contract |
| D2 noon | M2 → M3, M4 | Source audit summary |
| D3 | M2 → M5 | `nomenclature.csv` |
| D3 | M4 → M2, M3 | Stable PDF converter |
| D4 | M1 → all | Orchestrator available |
| D5 | all → M5 | Collections complete for coverage table |

Until a handoff lands, work offline on saved samples so nobody idles. If a source turns out blocked, record evidence (robots.txt line/screenshot + date) and switch to helping elsewhere; that evidence also justifies requesting the teacher's fallback corpus.

### Provisional drug list (names only, to be replaced by the teacher's official list)
Analgesics/anti-inflammatories: paracetamol, ibuprofen, diclofenac, ketoprofen, naproxen, aspirin, tramadol. Antibiotics: amoxicillin, amoxicillin-clavulanic acid, azithromycin, ciprofloxacin, cefixime, doxycycline. Antihypertensives: amlodipine, ramipril, enalapril, losartan, valsartan, bisoprolol, hydrochlorothiazide. (Extend to ~40 with the same classes. This is a list of names only, not medical content.)

---

## PART 13. LOOKING AHEAD (so you can anticipate dependencies)

- **Week 2:** section extraction (regex/title rules, LLM for irregular leaflets, JSON output, measured on 20 hand-verified leaflets); name normalization (Levenshtein, n-grams, dictionary; table on 40 variants; ambiguous names flagged).
- **Week 3:** retrieval comparison (BM25 vs embeddings, measured); RAG answers with citations; **deterministic number checker**; reconciliation using the source hierarchy; ≥10 annotated disagreements.
- **Week 4:** web UI (sources clickable with exact passage); ≥30 questions test set one-click rerun; final metrics; report; demo.

Likely ownership continuity: M3 → web-page section extraction; M4 → PDF section extraction and interaction lookup; M5 → name normalization, number checker, evaluation; M2 → reconciliation rules; M1 → answer pipeline integration and demo.

---

## PART 14. CURRENT STATUS AND OPEN QUESTIONS

- Teacher's official drug list: **not received** (use provisional list).
- Gemini model name: **not received** (read from `GEMINI_MODEL`).
- Teacher's fallback corpus: available on request if scraping is blocked.
- Source audit: **not started** (M2, D1-D2). Do not scrape any site until its audit decision is "automated".
- Coverage of ANPP RCP search: **unknown**.
- If any of this file's content conflicts with the teacher's latest instructions, **the teacher wins**; tell the team leader.

---

## PART 15. AI USAGE LOG FORMAT (for `AI_USAGE.md`)

```
| Date | Member | Tool | Purpose | What I changed/verified |
|------|--------|------|---------|-------------------------|
| 2026-11-09 | M3 | ChatGPT | Draft BeautifulSoup parser | Rewrote selectors, added tests, ran on 3 pages |
```
