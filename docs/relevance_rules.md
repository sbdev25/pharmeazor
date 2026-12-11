# docs/relevance_rules.md
# Relevance filter: labelling rules (M3)

Status: labelling rules DRAFT v2, written 2026-11-14 before any measurement (the rules sections below are unchanged). Filter v1 and its hand-label results were added on 2026-11-22: see the section Filter v1 and docs/report/relevance_results.md. Numbers appear only in that section.
Scope: decides which pages of collected documents are kept for the knowledge base. Offline only, on hand-saved samples.

## What "relevant" means (and does not mean)
- Relevant = useful content for the knowledge base (drug information). It says nothing about trust.
- Trust comes from `authority_level` and `source_version` in `DocumentRecord`, not from this filter.
  A relevant page from a level 4 site stays flagged as secondary downstream.

## Unit of labelling
- One row = one PDF page (page numbers follow the `[[PAGE n]]` markers). For HTML sources, one row = one saved page.
- A 6-page leaflet gives 6 rows, not 1.

## Keep (label = relevant)
A page is relevant if its main content is at least one of:
- Leaflet or RCP text: indications, contraindications, posology, adverse effects, interactions, composition, dosage form.
- Interaction information (drug A, drug B, level, description).
- Equivalents (same substance, dosage, form) or registration data (brand, DCI, ATC, form, dosage).

## Drop (label = not relevant)
- Prices, stock/availability, ads, promotions.
- Forums, blogs, social networks, supplements, medical devices.
- Navigation/search pages, contact, about, legal pages with no drug content.
- Pages inside a leaflet with no drug information (manufacturer address only, packaging/recycling notes, blank pages). PROPOSED, to confirm with M1.

## Edge cases (record each decision here)
- Page with drug content AND ads: label by main content; note "has ads".
- Demo/test data (e.g. Pharm'Net interactions): not relevant, note "demo data". Never collected anyway.
- No extractable text: try OCR first (M4). Label "unreadable" only if no text is obtained after the OCR attempt.
  "unreadable" rows are excluded from precision/recall and counted separately.

## Samples: eligibility rules
- Only original files saved by hand from the source, with a manifest row (source, URL, date, drug, SHA-256).
- Print-to-PDF or screenshot copies are NOT valid for measurement (they alter text layer and layout).
- Negative examples must be real pages from our own samples (navigation, search, legal pages).
  If there are none, say so in the report. Never create artificial negatives without labelling them "artificial".
- If fewer than 30 pages are available, report the real count. Never pad.

## Labelling table (one row per page, filled by hand)
| page_id | source | file (SHA-256 prefix) | page_no | label (relevant / not relevant / unreadable) | note | labelled_at |
|---------|--------|-----------------------|---------|-----------------------------------------------|------|-------------|

## How the metrics are computed (only after labelling)
- Ground truth = hand labels by one annotator (M3). Limit: no inter-annotator agreement.
- The filter predicts relevant / not relevant for each page.
- TP = predicted relevant and labelled relevant; FP = predicted relevant but labelled not relevant; FN = predicted not relevant but labelled relevant.
- Precision = TP / (TP + FP). Recall = TP / (TP + FN).
- Report raw counts with percentages. Do not estimate or round up.

## Known limits (to repeat in the report)
- Samples come mostly from one source (Pharm'Net leaflets), so most pages will be relevant: precision alone is weakly informative.
- Small sample: results are indicative, not general.

## Filter v1 (`convert/relevance.py`), added 2026-11-22

- Rule: an empty page is `unreadable`; a page with a French section-title word is `relevant`; otherwise a page of at least 450 characters is `relevant` and a shorter one is `not relevant`.
- Hand labels: 64 pages from 10 Pharm'Net documents (at most 10 pages per document, fixed seed): 62 relevant, 2 not relevant. Results and limits: `docs/report/relevance_results.md`.
- Scan pages (DOLIPRANE, DOLYC) were evaluated on the text layer embedded in the PDF; OCR was not tested.
- The pharmacology edge case (section 8) was not annotated in this sample: no label carries the note `out of scope: pharmacology`.
- A file without a manifest row (for example ALDACTONE) is not eligible for labelling.
