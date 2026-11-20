# AI usage log

Course rules: **declare** how you used AI, **understand** everything you submit, **build over time**, **verify**. Never send personal or confidential data to an AI service.

| Date | Member | Tool | Purpose | What I changed/verified |
|------|--------|------|---------|-------------------------|
| 2026-11-08 | M1 | Claude | Guidance on repo setup and branch protection | Followed steps in GitHub UI, verified settings myself |
| 2026-11-08 | M1 | Claude | Drafted email to teacher | Edited recipients and placeholders, sent myself |
| 2026-11-08 | M1 | Claude | Repo skeleton, .gitignore, requirements.txt, .env.example, README | Adapted commands to PowerShell, checked ignore rules with git check-ignore |
| 2026-11-09 | M1 | Claude | Drafted DocumentRecord schema, collector contract and tests | Fixed line length and black formatting, ran 10 tests, can explain every field |
| 2026-11-09 | M1 | Claude | Drafted SQLite documents table (store/db.py) and tests | Ran 10 tests plus ruff and black, can explain the UNIQUE content hash and duplicate skipping |
| 2026-11-09 | M1 | Claude | Helped review M4's PDF converter PR (#30) | Ran the 12 tests, added pillow to requirements.txt, confirmed the mixed -> pdf-scan rule |
| 2026-11-09 | M1 | Claude | Draft docs/contract.md (collector contract, schema, storage, PDF routing) | Cross-checked sections 2, 3 and 5 against models.py, db.py and pdf.py output; fixed non-empty field rules, ScannedPdfError attributes, doc_id rule |
| 2026-11-09 | M2 | Claude | Planning M2 tasks, robots.txt explanation, setup script | Read project file, ran setup, verified folders created |
| 2026-11-09 | M2 | Claude | Draft audit template and decision rules | Reviewed fields, will fill from real site visits |
| 2026-11-09 | M2 | Claude | Interpret ministry robots.txt evidence and word the decision | Ran checker on both hosts, checked footer, filled audit row |
| 2026-11-09 | M2 | Claude | Interpret Pharm'Net footer and robots evidence | Saved footer as evidence, flagged demo interactions, filled audit row |
| 2026-11-09 | M2 | Claude | Finalize MEDAlgérie audit entry and evidence index | Ran checker on both hosts, verified evidence files exist, updated audit |
| 2026-11-09 | M2 | Claude | Interpret dzair-pharma robots.txt and privacy policy | Ran checker on both hosts, saved evidence, filled audit row |
| 2026-11-09 | M2 | Claude | Built scripts/check_robots.py (robots.txt checker) and offline tests | Ran 4 tests, ran it on the audited domains, read the code and can explain how 404 and 401/403 are handled |
| 2026-11-10 | M2 | Claude | Interpret ANPP robots.txt evidence, manual sample and draft audit block 5 | Ran checker on 3 hosts, searched and opened 3 documents by hand, saved screenshots, recorded sample, can explain the provisional MANUAL decision |
| 2026-11-10 | M2 | Claude | Interpret ANSM robots.txt, legal notice and manual download notes; draft audit block 6 | Ran checker on 2 hosts, downloaded one PDF by hand (kept out of git), copied legal notice, saved screenshots, can explain the MANUAL decision |
| 2026-11-10 | M2 | Claude | Interpret robots outputs, draft source 7 audit blocks | Ran the checks, verified each claim against screenshots and notes, kept decision MANUAL |
| 2026-11-11 | M2 | Claude | Template for the nomenclature provenance note, gitignore exception | Filled every field myself from the downloaded file, checked with git check-ignore |
| 2026-11-13 | M2 | Claude | Help adding configs/nomenclature.csv to the PR: diagnosing LF/CRLF hash mismatch (core.autocrlf), adding .gitattributes with -text | Ran the checks myself, verified the stored blob SHA-256 matches the source CSV (47e3284e...c1396), kept the CSV bytes unchanged |
| 2026-11-13 | M2 | Claude | Fix PROVENANCE.txt (placeholder date, mixed SHA-256 field, mojibake) | Verified the xlsx SHA-256 and size myself before writing them, rewrote the file in VS Code |
| 2026-11-13 | M2 | Claude | Draft replies to M3 (sample collection rules) and scan-sample request | Edited the text, nothing was collected |
| 2026-11-10 | M5 | Claude | Drafted 40-name provisional drug list and CSV validation tests | Defined the columns myself, left atc_code/form/dosage empty (to be filled from sources), checked names against the project file, ran the tests |
| 2026-11-10 | M4 | Claude | Design and draft of convert/ocr.py and tests/test_ocr.py | Ran Tesseract probe on fictional scan, fixed ruff B905 (strict=True), ran 13 tests, checked marker format against convert_pdf |
| 2026-11-12 | M4 | Claude | Design and draft convert/clean.py and tests/test_clean.py | Chose operation defaults, fixed the CRLF marker bug in the guard, ran all tests locally, verified NFKC and \d behaviour |
| 2026-11-10 | M5 | Claude | Guide and code for the Groq LLM client (cache, call counter, retries, mocked tests) | Created the files myself, ran pytest and linters, ran the smoke test with my key |
| 2026-11-13 | M4 | Claude | Wording of Arabic-unverified note and test procedure | Ran the manual Arabic test myself, recorded the results in docs/ocr_arabic_status.md |
| 2026-11-09 | M3 | Claude | Guidance for manual site study + notes template | Filled notes from my own browser observations |
| 2026-11-12 | M3 | Claude | Guided manual study of dzair-pharma page source, drafted site-notes section | Ran the view-source checks myself, pasted real output, verified the notes against it |
| 2026-11-13 | M3 | Claude | Helped write MEDAlgérie notes section and align site decisions with M2's audit email | Checked robots.txt and terms page myself in the browser, reviewed git diff before committing |
| 2026-11-13 | M1 | Claude | Drafted store/ingest.py and tests/test_ingest.py | Ran the tests, fixed 3 failing tests (wrong ScannedPdfError arguments, invalid format value, duplicate-HTML test), replaced my own cleaner with M4's clean_text, verified 170 passed |
| 2026-11-17 | M2 | Claude | Drafted the reclassification of the 7 sources under the teacher's three-case rule in docs/source_audit.md | Checked each case against the dated evidence in docs/evidence/, reviewed the three judgment calls (dzair-pharma case 1, ANSM case 2, EMA case 3), edited the text before committing |
| 2026-11-15 | M2 | Claude | Help applying the three-case rule to ANPP evidence, hand-test protocol, drafts of anpp_finding.md and the search-tests file, status PDF | Ran every search and opened every document by hand, copied counts/pages/URLs/titles myself, saved the 17 PDFs, edited the drafts |
| 2026-11-14 | M2 | Claude | Draft of literal matching script (drug list vs nomenclature) and tests | Ran tests, ruff, black; reviewed each of the 13 "to verify" and 18 "no" rows against the sheet; fixed .gitattributes error; did not edit configs/drug_list.csv |
| 2026-11-13 | M1 | Claude | Drafted store/ingest.py and tests/test_ingest.py | Ran the tests, fixed 3 failing tests (wrong ScannedPdfError arguments, invalid format value, duplicate-HTML test), replaced my own cleaner with M4's clean_text, verified 170 passe
| 2026-11-15 | M3 | Claude | Guidance on ignoring hand-saved samples in Git (.gitignore rules, Git checks before commit) | Ran every command myself, pasted the outputs, checked ignore rules with git check-ignore and the diff with git diff --name-status before pushing |
| 2026-11-14 | M3 | Claude | Drafted relevance filter labelling rules (v1), then reviewed them against PROJECT_CONTEXT v3 and rewrote them (v2); guided safe git sync after M1's edits | Checked git diff and gsk_ grep myself, rejected print-to-PDF sample as invalid, kept the non-drug-page rule as a proposal for M1 to confirm, verified the v2 file with grep before committing |
| 2026-11-19 | M4 | ChatGPT | Reviewed PDF page classification for hidden OCR text and full-page scans; helped update detection logic and regression tests | Reviewed the code and tests; ran `pytest tests/test_pdf.py tests/test_ocr.py -q` (29 passed, 1 skipped) |
| 2026-11-19 | M3 | Claude | Wrote a one-off Pharm'Net manifest builder and src/pharmeazor/collect/pharmnet.py with its tests, reusing M1's manifest reader and record builder | Ran the manual-ingest CLI on a temporary database myself (new=6, failed=0), checked the PDF format rule and the sha256 values on my real files, replayed collect and ingest twice (second pass 0 new) before committing |
| 2026-11-18 | M3 | Claude | Guided and wrote scripts/make_name_variants.py and its tests (name-variant test set from nomenclature.csv and drug_list.csv, following M5's format) | Ran every command myself and pasted the outputs; checked all generated rows against nomenclature.csv with tests/test_name_variants_file.py (17 tests passed); investigated the rows that failed (brands with several DCI strings) before committing |
| 2026-11-18 | M2 | Claude | Helped adapt the nomenclature parser to the 2026 layout and write synthetic tests | Reviewed the code, ran pytest/black/ruff, ran the parser on the real file and checked row count, columns, status values |
| 2026-11-18 | M2 | Claude | Guided the replacement of configs/nomenclature.csv with the 2026-08 table and the update of the constants in scripts/match_drug_list.py | Ran the parser and the script myself, checked the SHA-256 values and the header of the output, read the 17/22/1 counts, ran pytest, black and ruff |
| 2026-11-17 | M2 | Claude | Helped read the structure of the new MIPH nomenclature file and rewrote PROVENANCE.txt for it | Ran every check myself (sheet names, header row, row counts, SHA-256, column values), edited the text, removed the superseded text (kept in git history) |
| 2026-11-18 | M2 | Claude | Helped adapt the nomenclature parser to the 2026 layout and write synthetic tests | Reviewed the code, ran pytest/black/ruff, ran the parser on the real file and checked row count, columns, status values |
| 2026-11-20 | M2 | Claude | Helped prepare the manifest of the 17 ANPP RCP files | Checked every file_path against the disk, fixed one path with a comma, checked 11 columns |
| 2026-11-20 | M2 | Claude | Script to fix the ANPP manifest after M1's review (spelling from drug_list.csv, SHA-256 per PDF, combinations moved out) | Read the diff line by line, ran the script and checked 17 distinct hashes and the 10/7 split, confirmed collected_at myself as the person who saved the files |

