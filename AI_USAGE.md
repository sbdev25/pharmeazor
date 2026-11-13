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
| 2026-11-10 | M5 | Claude | Drafted 40-name provisional drug list and CSV validation tests | Defined the columns myself, left atc_code/form/dosage empty (to be filled from sources), checked names against the project file, ran the tests |
| 2026-11-10 | M4 | Claude | Design and draft of convert/ocr.py and tests/test_ocr.py | Ran Tesseract probe on fictional scan, fixed ruff B905 (strict=True), ran 13 tests, checked marker format against convert_pdf |
<<<<<<< HEAD
| 2026-11-12 | M4 | Claude | Design and draft convert/clean.py and tests/test_clean.py | Chose operation defaults, fixed the CRLF marker bug in the guard, ran all tests locally, verified NFKC and \d behaviour |
=======
| 2026-11-10 | M5 | Claude | Guide and code for the Groq LLM client (cache, call counter, retries, mocked tests) | Created the files myself, ran pytest and linters, ran the smoke test with my key |
>>>>>>> origin/develop
