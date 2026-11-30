# Pharmeazor ontology v0

Status: proposal v0 by M2, for M1 and M4 to review. Nothing here is a drug fact.
Scope: the minimal graph (`kg/store.py`, `kg/build.py`). It is built only from structured
sources first. It starts only if the answer chain runs 5 questions end to end (checkpoint D4).

## 1. Node types (6)

| Type | Identifier | Attributes | Comes from |
|---|---|---|---|
| Drug | DCI as written in `configs/nomenclature.csv` | `name`, `atc` (optional, flagged "unconfirmed" until checked in an official source) | nomenclature rows |
| Brand | commercial name as written | `name`, `form`, `dosage` (as printed, never normalized) | nomenclature rows |
| Document | `doc_id` | `source_name`, `authority_level` (1-4), `source_version`, `collected_at`, `source_url` | `DocumentRecord` (manifest) |
| Section | `doc_id` + section name + page span | `kind` (indications, contraindications, posology, interactions), `pages` | section splitter output |
| InteractionClass | class name exactly as printed by ANSM | `name` | ANSM rows |
| Disagreement (optional) | row id in `eval/disagreements.csv` | `drug`, `field`, `winner`, `reason` | the disagreement log |

## 2. Relations (7)

| Relation | From, to | Attributes | Provenance |
|---|---|---|---|
| `BRAND_OF` | Brand, Drug | none | nomenclature row reference |
| `DOCUMENTS` | Document, Drug | none | manifest row (doc_id, source, URL, date) |
| `HAS_SECTION` | Document, Section | none | doc_id, page span |
| `INTERACTS_WITH` | Drug, Drug or Drug, InteractionClass | `level` (one of the 4 ANSM levels), `source_version` | ANSM row reference (row, `source_page`) |
| `CONTRAINDICATED_WITH` (optional) | Drug, Drug | none | doc_id, page, verbatim quote verified by script |
| `CONFLICTS_WITH` | Section, Section | `field`, `winner_by_hierarchy` | row of `eval/disagreements.csv` |
| `SUPERSEDES` | Document, Document | none | manifest row (versions of the same source) |

## 3. Provenance rule (rule 13)

- Every edge carries `doc_id`, `page`, and either a verbatim `quote` or a `row_ref`.
  `add_edge` raises if provenance is missing. The target is 100 % of edges with provenance.
- A text-derived edge is accepted only if a script finds the quote verbatim in the cited
  passage. No edge comes from a language model alone, and none from memory.
- Page numbering differs by source: ingested text uses `[[PAGE n]]` (1-based), while the
  ANSM `source_page` is 0-based. Each edge stores the convention of its source and the
  builder does not mix them silently.
- ANSM pairs are stored in both directions in the source: the graph reports **distinct
  pairs**, never rows. "N interactions found" is never a safety statement.
- ANSM class names stay InteractionClass nodes. **No class membership is invented**
  (a Drug is never linked to a class unless a source row says so).
- An ANSM name that the normalizer cannot match to a nomenclature DCI stays flagged
  "unmatched". It is never guessed. (Proposal: M1 and M4 confirm.)
- Two ANSM rows on page 19 have no level: they are kept and flagged, never filled.

## 4. What is NOT modelled

- Any drug fact typed from memory: indications, doses, contraindications, ATC codes.
  Text content stays in the passages, not in nodes.
- HOLD rows (DailyMed found-but-not-ingested, BUTAFEN proof sheets, ANPP combinations).
- Pharm'Net interactions (demo data, never used).
- EMA (nothing ingested for the pilot).
- Patient context, prescriptions, prices, stocks, supplements and devices.
- Edges produced by a language model, and any inferred class membership.
- Absence of an edge: "no edge" never means "no interaction" or "safe".

## 5. Competency questions

| # | Question | Answered by |
|---|---|---|
| 1 | Which sources document drug X, at what level and version? | `DOCUMENTS` to Document attributes |
| 2 | Which interaction rows involve X, at which level? | `INTERACTS_WITH` with `level`, `row_ref` |
| 3 | Which brand names map to more than one DCI? | `BRAND_OF` (Brand with several Drug targets) |
| 4 | Where do two sources differ on the same field for the same drug? | `CONFLICTS_WITH` and Disagreement |
| 5 | For an answer, which document and page support each element? | edge provenance, `HAS_SECTION`, `DOCUMENTS` |

## 6. Tools and limits

networkx in memory with JSON/GraphML export (git-ignored) and one figure. No graph
database server. Limits: 6 node types, 7 relations. A new type or relation needs an
issue for M1.

## 7. Attributes taken from source columns

Column names below are copied from the files: `configs/nomenclature.csv` (23 columns), `configs/drug_list.csv`, the manifest CSV columns (`data/manual/manifest_*.csv`, same header in all nine files) and the ANSM parser (`src/pharmeazor/convert/ansm.py`, class `AnsmRow`). Nothing is added to sections 1 and 2; this section only says where each existing attribute comes from.

| Node or relation | Attribute | Source column |
|---|---|---|
| Drug | `name` | nomenclature `dci` |
| Drug | `atc` (optional) | `configs/drug_list.csv`, column `Code ATC (indicatif)`. The nomenclature has no ATC column. Stays "unconfirmed". |
| Brand | `name` | nomenclature `brand` |
| Brand | `form`, `dosage` | nomenclature `form`, `dosage` (as printed) |
| Document | `source_name` | manifest `source` |
| Document | `authority_level`, `source_version`, `collected_at`, `source_url` | manifest columns of the same names |
| Document | `doc_id` | assigned by storage at ingestion, not a manifest column |
| INTERACTS_WITH | `level` | ANSM `level`. When the level is composite or missing, `level` is empty and `level_raw` is kept. Never filled. |
| INTERACTS_WITH | `source_version` | manifest `source_version` of the ANSM document |
| INTERACTS_WITH | row reference | ANSM `source_page` (0-based) and the row position in the parsed table |
| InteractionClass | `name` | ANSM `drug_a` or `drug_b` when the printed name is a class. No membership is invented. |

**Row reference for nomenclature edges (proposal for M4):** `row_number` together with `source_sha256`. The columns `source_sheet_row`, `source_file` and `source_sheet` also exist.

**Columns not modelled in v0:** nomenclature `registration_number`, `code`, `packaging`, `list_class`, `p1`, `p2`, `obs`, `holder`, `holder_country`, `registration_date_initial`, `registration_date_final`, `type`, `stability_duration`. Nomenclature `status` is not modelled: the meaning of its letters F and I is unknown (open question to the teacher). ANSM `drug_a_note` (free text, "Voir aussi") and `description` are not edge attributes; they stay reachable through the row reference. Manifest `file_path`, `drug`, `language`, `format`, `doc_type` and `notes` are not modelled.

**Rows without level:** the two ANSM rows without level (page 19, per the manifest note) give an edge without `level`. The level is never filled.
