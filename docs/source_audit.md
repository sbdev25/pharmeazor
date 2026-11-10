<!-- docs/source_audit.md -->
# Source audit (Week 1)

Owner: M2. Rule: no automated collection before a source is marked AUTOMATED here.
Everything below is "verified" only if a date and an evidence file are given.

## Summary table

| # | Source | Authority | Domain(s) checked | robots.txt result | Terms result | Decision | `robots_status` | Evidence |
|---|---|---|---|---|---|---|---|---|
| 1 | Ministry nomenclature | 2 | www.miph.gov.dz, miph.gov.dz | Empty Disallow, both hosts (2026-11-09) | No terms page found | MANUAL | manual | ministry_robots_2026-11-09.txt, ministry_nowww_robots_2026-11-09.txt, ministry_terms_2026-11-09.png |
| 2 | Pharm'Net | 4 | pharmnet-dz.com | `Allow: /`; only admin/account paths disallowed (2026-11-09) | No terms page found; private publisher; interactions stated to be demo data | MANUAL | manual | pharmnet_robots_2026-11-09.txt, pharmnet_footer_2026-11-09.txt, pharmnet_footer_2026-11-09.png |
| 3 | MEDAlgérie | 4 | TODO | TODO | TODO | TODO | TODO | TODO |
| 4 | dzair-pharma | 4 | TODO | TODO | TODO | TODO | TODO | TODO |
| 5 | ANPP RCP/leaflets | 1 | TODO | TODO | TODO | TODO | TODO | TODO |
| 6 | ANSM Thésaurus | 3 | TODO | TODO | TODO | TODO | TODO | TODO |
| 7 | DailyMed / EMA | 3 | TODO | TODO | TODO | TODO | TODO | TODO |

## Per-source detail

Copy this block once per source.

### 1. Ministry nomenclature
- Teacher's claim: list page forbids automation via robots.txt. **Not confirmed on 2026-11-09.**
- Date checked: 2026-11-09
- Pages we need: https://www.miph.gov.dz/fr/liste-des-medicaments-enregistres-en-algerie/ and the .xlsx at /fr/wp-content/uploads/2025/09/liste-des-medicaments-enrgistres-2025.xlsx
- robots.txt exact lines (both hosts):
  User-agent: *
  Disallow:
- Terms: no terms or legal page found in footer (screenshot saved). Reuse unverified.
- Decision: MANUAL (wording above)
- Open question for the teacher (via M1): "The project file says the ministry's robots.txt forbids automated access, but on 2026-11-09 it did not on either host for the list page and the .xlsx. Which page did you mean, and may we reuse the list in the project?"

### 2. Pharm'Net
- Teacher's claim: figures from 2017, terms not stated. **Terms still not found on 2026-11-09.**
- Date checked: 2026-11-09
- Domain: pharmnet-dz.com. Pages tested: /recherche.aspx and one drug page
- robots.txt exact lines: `User-agent: *`, `Allow: /`, and `Disallow:` for /administration, /admin-utilisateurs, /admin-comptes, /admin-publicites, /admin-devis-labo, /mon-profil, /notifications, /tableau-de-bord, /connexion
- Checker output: both tested paths allowed; no crawl-delay
- Terms: no terms page found. Login not required for product pages.
- Footer statements (site's own claims, unverified): published by SARL E-SAHTI; "connecté à la base officielle (nomenclature juillet 2026)"; interactions are "un jeu de démonstration" and do not replace the reference thesaurus.
- Decision: MANUAL. Reason: robots.txt allows the tested pages, but no terms were found, the publisher is a private company, and reuse is unverified. Level 4. Small manual sample only. **Do not use its interactions.**
- license_notes: Private publisher (SARL E-SAHTI); no terms page found 2026-11-09, reuse unverified; site says interactions are demo data; manual sample only.
- Open question for the teacher (via M1): May we use a small manual sample for identification/equivalents, or drop it? May we automate sites that state no terms?

## Evidence index

| File | What it is | Date |
|---|---|---|
| TODO | TODO | TODO |