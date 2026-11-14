# Relevance filter: labelling rules (M3)

Status: DRAFT. Written before any measurement. No numbers here are results.
Scope: decides which collected pages/documents are kept for the knowledge base. Offline only, on hand-saved samples.

## Keep (label = relevant)
A page or document is relevant if its main content is at least one of:
- Leaflet or RCP text (indications, contraindications, posology, adverse effects, interactions).
- Interaction information (drug A, drug B, level, description).
- Equivalents (same substance, dosage, form) or registration data (brand, DCI, ATC, form, dosage).

## Drop (label = not relevant)
- Prices, stock/availability, ads, promotions.
- Forums, blogs, social networks, supplements, medical devices.
- Navigation/search pages, contact, about, legal pages with no drug content.

## Edge cases (to decide with the team, record each decision here)
- Page with drug content AND ads: label by main content; note "has ads".
- Demo/test data (e.g. Pharm'Net interactions): label not relevant, note "demo data".
- Unreadable or scanned page: label "unreadable", excluded from precision/recall, counted separately.

## Labelling table (one row per page, filled by hand)
| page_id | source | file | label (relevant / not relevant / unreadable) | note |
|---------|--------|------|-----------------------------------------------|------|

## How the metrics are computed (after labelling 30 pages)
- Ground truth = my hand labels.
- The filter predicts relevant / not relevant for each page.
- TP = predicted relevant and labelled relevant; FP = predicted relevant but labelled not relevant; FN = predicted not relevant but labelled relevant.
- Precision = TP / (TP + FP). Recall = TP / (TP + FN).
- Report the raw counts with the percentages. Do not estimate or round up.