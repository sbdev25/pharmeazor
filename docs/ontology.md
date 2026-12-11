# Pharmeazor ontology v0

Status: proposal v0 by M2, for M1 and M4 to review. Nothing here is a drug fact.
Scope: the minimal graph (`kg/store.py`, `kg/build.py`). It is built only from structured
sources first. It starts only if the answer chain runs 5 questions end to end (checkpoint D4).

## 1. Node types (7)

Status: **built** = created by code in `kg/build.py` or `kg/build_ansm.py` (checked on
commit 5387744). **Allowed, not built** = accepted by `NODE_TYPES` in `kg/store.py`, but no
code creates it yet. "Not built" is not "zero nodes".

| Type | Status | Identifier | Attributes | Comes from |
|---|---|---|---|---|
| Drug | built | `drug:<name>`, name as in `configs/pilot_set.csv` | `name`, `pilot_status` ("confirmed" or "to_verify"). `atc` is not set. | `configs/pilot_set.csv`, role `pilot` only (reserve drugs get no node) |
| Brand | allowed, not built | commercial name as written | `name`, `form`, `dosage` (as printed, never normalized) | nomenclature rows |
| Document | built | `doc_id` | `source_name`, `authority_level` (1-4), `collected_at`, `source_url`, `language`, `format`, `source_version` (only when the manifest row has one) | lookup row joined to exactly one manifest row |
| Section | allowed, not built | `doc_id` + section name + page span | `kind`, `pages` | section splitter output |
| InteractionClass | allowed, not built | class name exactly as printed by ANSM | `name` | ANSM rows |
| InteractionPartner | built | `partner:<normalized name>` (upper case, accents removed) | `name` (as printed in the ANSM CSV, first form seen), `match_status` | ANSM rows (the non-pilot side of a pair) |
| Disagreement (optional) | allowed, not built | row id in `eval/disagreements.csv` | `drug`, `field`, `winner`, `reason` | the disagreement log |

**InteractionPartner** (introduced by M4, approved by M1). The other name of an ANSM pair
that involves a pilot drug. It keeps the name as printed. The Thesaurus also prints some
class names, and the code cannot tell which names those are. So a partner may be a class
or a single drug, and nothing is claimed either way. No Drug node is ever linked from a
partner.

`match_status` (meanings fixed by M1, 3 Dec 2026):
- `matched`: exactly one pilot drug by a deterministic rule. In the current code a matched
  name becomes a `Drug` node, so **no InteractionPartner carries `matched`**.
- `ambiguous`: several candidates, or a salt, longer form or combination (`classify_dci`
  returns `salt` or `combo`), or a salt/hydrate case still waiting for M5.
- `unmatched`: no candidate.
- Neither `ambiguous` nor `unmatched` ever creates a link to a Drug node.

## 2. Relations (7)

Status as in section 1. Only `DOCUMENTS` and `INTERACTS_WITH` are built.

| Relation | Status | From, to | Attributes | Provenance |
|---|---|---|---|---|
| `DOCUMENTS` | built | Document, Drug | `pilot_status` ("to_verify" only, when the drug is to verify) | `doc_id` + `row_ref` = `<manifest file> data_row=<n>` (1-based, header excluded). A document whose drug is not a pilot drug (the ANSM document) gets no edge. |
| `INTERACTS_WITH` | built | Drug, Drug or Drug, InteractionPartner. One edge per distinct unordered pair, never per row. | `source_version`, `dci_printed`, `level`, `level_raw`, `level_conflict` and `level_raws_seen` (only on conflict), `pilot_status` (only for to-verify drugs) | `doc_id` + `row_ref` = `<csv name> data_rows=<n,...> sha256_16=<prefix>` + `page` (the first row's `source_page`) with `page_base` 0 |
| `BRAND_OF` | allowed, not built (waits for the Ministry rows) | Brand, Drug | none | nomenclature row reference |
| `HAS_SECTION` | allowed, not built | Document, Section | none | doc_id, page span |
| `CONTRAINDICATED_WITH` (optional) | allowed, not built | Drug, Drug | none | doc_id, page, verbatim quote verified by script |
| `CONFLICTS_WITH` | allowed, not built | Section, Section | `field`, `winner_by_hierarchy` | row of `eval/disagreements.csv` |
| `SUPERSEDES` | allowed, not built | Document, Document | none | manifest row (versions of the same source) |

`level` is copied from the ANSM parser as stored. It is empty when the printed level is
composite (several codes joined by a dash) or missing, and then `level_raw` keeps what was
printed. Composite codes are not decoded and never reduced to one level. If the rows of one
pair disagree, the edge has `level_conflict` and no level.

## 3. Provenance rule (rule 13)

- Every edge carries a non-empty `doc_id` and at least one of a verbatim `quote` or a
  `row_ref`. `page` is optional: when present it must be an int with `page_base` 0 or 1
  (`page >= page_base`), and `page_base` without `page` is refused. Table rows are cited
  with `row_ref` and no page. Any other provenance field is refused. `add_edge` raises
  `ProvenanceError` otherwise, and `GraphStore.load` re-checks every edge. This is what the
  store enforces; the share of edges with valid provenance is measured on the real build,
  not assumed.
- A text-derived edge is accepted only if a script finds the quote verbatim in the cited
  passage. No edge comes from a language model alone, and none from memory.
- Page numbering differs by source: ingested text uses `[[PAGE n]]` (1-based), while the
  ANSM `source_page` is 0-based. Each edge stores the convention of its source and the
  builder does not mix them silently.
- ANSM pairs are stored in both directions in the source: the graph reports **distinct
  pairs**, never rows. "N interactions found" is never a safety statement.
- ANSM class names stay InteractionClass nodes. **No class membership is invented**
  (a Drug is never linked to a class unless a source row says so). The current builder
  creates no InteractionClass node; every non-pilot partner is an InteractionPartner with
  its printed name.
- An ANSM name that the normalizer cannot match to a nomenclature DCI stays flagged
  "unmatched". It is never guessed. (Confirmed by M1, 3 Dec 2026. Salt or combination
  forms are flagged "ambiguous".)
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
database server. Limits: 7 node types, 7 relations. A new type or relation needs an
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
| INTERACTS_WITH | `source_version` | `version` column of the ANSM CSV, read from the first row of the pair (`build_ansm.py`). Not read from the manifest. |
| INTERACTS_WITH | row reference | ANSM `source_page` (0-based) and the row position in the parsed table |
| InteractionClass | `name` | ANSM `drug_a` or `drug_b` when the printed name is a class. No membership is invented. |
| InteractionPartner | `name`, `match_status` | ANSM `drug_a` or `drug_b` (the side that is not an exact pilot drug). `match_status` is computed by the builder with `classify_dci`, not read from a column. |

**Row reference for nomenclature edges (proposal for M4):** `row_number` together with `source_sha256`. The columns `source_sheet_row`, `source_file` and `source_sheet` also exist.

**Columns not modelled in v0:** nomenclature `registration_number`, `code`, `packaging`, `list_class`, `p1`, `p2`, `obs`, `holder`, `holder_country`, `registration_date_initial`, `registration_date_final`, `type`, `stability_duration`. Nomenclature `status` is not modelled: the meaning of its letters F and I is unknown (open question to the teacher). ANSM `drug_a_note` (free text, "Voir aussi") and `description` are not edge attributes; they stay reachable through the row reference. Manifest `file_path`, `drug`, `language`, `format`, `doc_type` and `notes` are not modelled.

**Rows without level:** the two ANSM rows without level (page 19, per the manifest note) give an edge without `level`. The level is never filled.

## 8. First run on real data (2026-12-03)

Run on branch `feat/kg-build` at commit 5387744, in memory, from files kept outside the
repository (`doc_lookup.csv`, `ministry_rows.csv`, `interactions_ansm.csv`). No build CLI
exists yet; a scratch script outside the repository produced these counts.

| Item | Result |
|---|---|
| Nodes | 89: Drug 10, Document 37, InteractionPartner 42 |
| Edges | 79: DOCUMENTS 36, INTERACTS_WITH 43 |
| Provenance | 79 of 79 edges = 100 %, recomputed independently of `GraphStore` |
| ANSM | 3,218 rows, 43 distinct pairs, 42 partners |
| Ministry | 334 of 334 (doc_id, row_number) pairs found in `configs/nomenclature.csv` |

- Brand, Section, InteractionClass and Disagreement nodes, and the five other relations
  (including `BRAND_OF`), are **not built**. The 334 Ministry rows were only checked
  against `nomenclature.csv`: no Brand node and no `BRAND_OF` edge exists. Completeness of
  brands per drug is not verified.
- The 100 % share shows that the provenance references are **formally valid** (allowed
  fields, `doc_id` present as a Document node, `quote` or `row_ref` present, consistent
  `page` and `page_base`). It does **not** show that the content of each reference is
  correct.
- Distinct pairs, never rows. 5 pilot drugs have no pair under their exact DCI name
  (ibuprofène, amoxicilline, ramipril, valsartan, bisoprolol). This means no pair under
  that name, **not** "no interaction".
- 8 of the 43 pairs have a composite level: `level` is empty and `level_raw` keeps the
  printed codes. The codes are not decoded.
