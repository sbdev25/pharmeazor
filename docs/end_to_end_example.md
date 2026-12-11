# End-to-end example: ARICLARE and atorvastatine

Question: *Quelle est l'interaction entre ARICLARE et l'atorvastatine ?*

## Read this first (limits)

- This is a **development example** (one question, n=1). It shows the flow and the trace, it does not measure quality.
- **The code changed between run 1 and run 2** (cited ANSM rows are pinned first, and the brand fact from the nomenclature is given to the model). The two runs are not the same system.
- Answers were compared with the ANSM rows by hand with AI help. They are **not pharmacist-validated**.
- The answer text does not state the Thesaurus version; per the trace it is only recorded there.
- The plain chain without the graph may also answer this question (see the last section): the graph adds traceability here, not necessarily retrieval.
- ANSM pairs found for a drug are never a safety statement.

## Run 1 (before the code change)

- Status: **refused**
- Reason: Les passages fournis ne contiennent aucune information sur l'interaction entre ARICLARE et l'atorvastatine.
- Retrieved passages: doc_de429fd7decd-01033, doc_de429fd7decd-00398, doc_de429fd7decd-00392
- Unsupported numbers: []

Trace:

- `{"step": "detect", "drug": null, "category": "interactions"}`
- `{"step": "route", "route": "graph", "reason": "deux noms du graphe dans la question"}`
- `{"step": "hop", "from": "ARICLARE", "relation": "BRAND_OF", "to": "clarithromycine", "provenance": {"doc_id": "doc_a9c25fa5a049", "row_ref": "configs/nomenclature.csv row_number=3024"}}`
- `{"step": "hop", "from": "doc_391eed4ba55e", "relation": "DOCUMENTS", "to": "clarithromycine", "provenance": {"doc_id": "doc_391eed4ba55e", "row_ref": "manifest_dailymed_verified.csv data_row=6"}}`
- `{"step": "hop", "from": "doc_6c6d592e972f", "relation": "DOCUMENTS", "to": "clarithromycine", "provenance": {"doc_id": "doc_6c6d592e972f", "row_ref": "manifest_dailymed_verified.csv data_row=5"}}`
- `{"step": "hop", "from": "doc_a9c25fa5a049", "relation": "DOCUMENTS", "to": "clarithromycine", "provenance": {"doc_id": "doc_a9c25fa5a049", "row_ref": "manifest_nomenclature.csv data_row=5"}}`
- `{"step": "hop", "from": "clarithromycine", "relation": "INTERACTS_WITH", "to": "ATORVASTATINE", "provenance": {"doc_id": "doc_de429fd7decd", "row_ref": "interactions_ansm.csv data_rows=393,691 sha256_16=39a5e8c318a45bf1", "page": 35, "page_base": 0}, "attrs": {"source_version": "15 Sept 2023", "level": "précaution d'emploi", "level_raw": "Précaution d'emploi"}}`
- `{"step": "retrieve", "method": "bm25+graph", "passages": [{"passage_id": "doc_de429fd7decd-01033", "doc_id": "doc_de429fd7decd", "page": null}, {"passage_id": "doc_de429fd7decd-00398", "doc_id": "doc_de429fd7decd", "page": null}, {"passage_id": "doc_de429fd7decd-00392", "doc_id": "doc_de429fd7decd", "page": null}]}`
- `{"step": "llm", "cached": false}`
- `{"step": "gate", "name": "model_refusal", "ok": false}`
- `{"step": "rules", "applied": ["R8"]}`
- `{"step": "final", "status": "refused"}`

## Run 2 (after the code change)

- Status: **answered**
- Retrieved passages: doc_de429fd7decd-00393, doc_de429fd7decd-00691, doc_a9c25fa5a049-00002
- Unsupported numbers: []

Answer (French, as produced):

> L'association entre ARICLARE (clarithromycine) et l'atorvastatine est classée en précaution d'emploi. Il faut utiliser des doses plus faibles d'atorvastatine, et si l'objectif thérapeutique n'est pas atteint, recourir à une autre statine non concernée par cette interaction. Le risque d'effets indésirables, notamment de rhabdomyolyse, est majoré du fait d'une diminution du métabolisme hépatique de l'atorvastatine.

Citation (doc_de429fd7decd, page None): `Utiliser des doses plus faibles d'hypocholestérolémiant. Si l'objectif thérapeutique n'est pas atteint, utiliser une autre statine non concernée par ce type d'interaction. Risque majoré d'effets indésirables (concentration-dépendants) à type de rhabdomyolyse, par diminution du métabolisme hépatique de l'hypocholesterolémiant.`

Citation (doc_de429fd7decd, page None): `level: Précaution d'emploi`

Trace:

- `{"step": "detect", "drug": null, "category": "interactions"}`
- `{"step": "route", "route": "graph", "reason": "deux noms du graphe dans la question"}`
- `{"step": "hop", "from": "ARICLARE", "relation": "BRAND_OF", "to": "clarithromycine", "provenance": {"doc_id": "doc_a9c25fa5a049", "row_ref": "configs/nomenclature.csv row_number=3024"}}`
- `{"step": "hop", "from": "doc_391eed4ba55e", "relation": "DOCUMENTS", "to": "clarithromycine", "provenance": {"doc_id": "doc_391eed4ba55e", "row_ref": "manifest_dailymed_verified.csv data_row=6"}}`
- `{"step": "hop", "from": "doc_6c6d592e972f", "relation": "DOCUMENTS", "to": "clarithromycine", "provenance": {"doc_id": "doc_6c6d592e972f", "row_ref": "manifest_dailymed_verified.csv data_row=5"}}`
- `{"step": "hop", "from": "doc_a9c25fa5a049", "relation": "DOCUMENTS", "to": "clarithromycine", "provenance": {"doc_id": "doc_a9c25fa5a049", "row_ref": "manifest_nomenclature.csv data_row=5"}}`
- `{"step": "hop", "from": "clarithromycine", "relation": "INTERACTS_WITH", "to": "ATORVASTATINE", "provenance": {"doc_id": "doc_de429fd7decd", "row_ref": "interactions_ansm.csv data_rows=393,691 sha256_16=39a5e8c318a45bf1", "page": 35, "page_base": 0}, "attrs": {"source_version": "15 Sept 2023", "level": "précaution d'emploi", "level_raw": "Précaution d'emploi"}}`
- `{"step": "graph_fact", "note": "Nomenclature : ARICLARE = clarithromycine."}`
- `{"step": "retrieve", "method": "bm25+graph", "passages": [{"passage_id": "doc_de429fd7decd-00393", "doc_id": "doc_de429fd7decd", "page": null}, {"passage_id": "doc_de429fd7decd-00691", "doc_id": "doc_de429fd7decd", "page": null}, {"passage_id": "doc_a9c25fa5a049-00002", "doc_id": "doc_a9c25fa5a049", "page": null}]}`
- `{"step": "llm", "cached": false}`
- `{"step": "gate", "name": "quote_in_passage", "ok": true}`
- `{"step": "tool:check_numbers", "ok": true, "unsupported": []}`
- `{"step": "rules", "applied": ["R4", "R7"]}`
- `{"step": "final", "status": "answered"}`

## Plain chain, BM25, without the graph (same question)

- Status: **answered**
- Retrieved passages: doc_de429fd7decd-00393, doc_de429fd7decd-00691, doc_a9c25fa5a049-00002
- Unsupported numbers: []

Answer (French, as produced):

> L'association entre ARICLARE (clarithromycine) et l'atorvastatine est classée en précaution d'emploi. Il faut utiliser des doses plus faibles d'atorvastatine, et si l'objectif thérapeutique n'est pas atteint, recourir à une autre statine non concernée par cette interaction. Le risque d'effets indésirables, notamment de rhabdomyolyse, est majoré du fait d'une diminution du métabolisme hépatique de l'atorvastatine.

Citation (doc_de429fd7decd, page None): `Utiliser des doses plus faibles d'hypocholestérolémiant. Si l'objectif thérapeutique n'est pas atteint, utiliser une autre statine non concernée par ce type d'interaction. Risque majoré d'effets indésirables (concentration-dépendants) à type de rhabdomyolyse, par diminution du métabolisme hépatique de l'hypocholesterolémiant.`

Citation (doc_de429fd7decd, page None): `level: Précaution d'emploi`

Trace:

- `{"step": "detect", "drug": null, "category": "interactions"}`
- `{"step": "route", "route": "graph", "reason": "deux noms du graphe dans la question"}`
- `{"step": "hop", "from": "ARICLARE", "relation": "BRAND_OF", "to": "clarithromycine", "provenance": {"doc_id": "doc_a9c25fa5a049", "row_ref": "configs/nomenclature.csv row_number=3024"}}`
- `{"step": "hop", "from": "doc_391eed4ba55e", "relation": "DOCUMENTS", "to": "clarithromycine", "provenance": {"doc_id": "doc_391eed4ba55e", "row_ref": "manifest_dailymed_verified.csv data_row=6"}}`
- `{"step": "hop", "from": "doc_6c6d592e972f", "relation": "DOCUMENTS", "to": "clarithromycine", "provenance": {"doc_id": "doc_6c6d592e972f", "row_ref": "manifest_dailymed_verified.csv data_row=5"}}`
- `{"step": "hop", "from": "doc_a9c25fa5a049", "relation": "DOCUMENTS", "to": "clarithromycine", "provenance": {"doc_id": "doc_a9c25fa5a049", "row_ref": "manifest_nomenclature.csv data_row=5"}}`
- `{"step": "hop", "from": "clarithromycine", "relation": "INTERACTS_WITH", "to": "ATORVASTATINE", "provenance": {"doc_id": "doc_de429fd7decd", "row_ref": "interactions_ansm.csv data_rows=393,691 sha256_16=39a5e8c318a45bf1", "page": 35, "page_base": 0}, "attrs": {"source_version": "15 Sept 2023", "level": "précaution d'emploi", "level_raw": "Précaution d'emploi"}}`
- `{"step": "graph_fact", "note": "Nomenclature : ARICLARE = clarithromycine."}`
- `{"step": "retrieve", "method": "bm25+graph", "passages": [{"passage_id": "doc_de429fd7decd-00393", "doc_id": "doc_de429fd7decd", "page": null}, {"passage_id": "doc_de429fd7decd-00691", "doc_id": "doc_de429fd7decd", "page": null}, {"passage_id": "doc_a9c25fa5a049-00002", "doc_id": "doc_a9c25fa5a049", "page": null}]}`
- `{"step": "llm", "cached": true}`
- `{"step": "gate", "name": "quote_in_passage", "ok": true}`
- `{"step": "tool:check_numbers", "ok": true, "unsupported": []}`
- `{"step": "rules", "applied": ["R4", "R7"]}`
- `{"step": "final", "status": "answered"}`

