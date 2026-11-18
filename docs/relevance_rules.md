# docs/relevance_rules.md
# Relevance filter: labelling rules (M3)

Status: DRAFT v2. Last updated: 2026-11-14. Written before any measurement. No numbers here are results.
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