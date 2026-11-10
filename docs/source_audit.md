<!-- docs/source_audit.md -->
# Source audit (Week 1)

Owner: M2. Rule: no automated collection before a source is marked AUTOMATED here.
Everything below is "verified" only if a date and an evidence file are given.

## Summary table

| # | Source | Authority | Domain(s) checked | robots.txt result | Terms result | Decision | `robots_status` | Evidence |
|---|---|---|---|---|---|---|---|---|
| 1 | Ministry nomenclature | 2 | www.miph.gov.dz, miph.gov.dz | Empty Disallow, both hosts (2026-11-09) | No terms page found | MANUAL | manual | ministry_robots_2026-11-09.txt, ministry_nowww_robots_2026-11-09.txt, ministry_terms_2026-11-09.png, ministry_terms_2026-11-09.txt |
| 2 | Pharm'Net | 4 | pharmnet-dz.com | `Allow: /`; only admin/account paths disallowed (2026-11-09) | No terms page found; private publisher; interactions stated to be demo data | MANUAL | manual | pharmnet_robots_2026-11-09.txt, pharmnet_footer_2026-11-09.txt, pharmnet_footer_2026-11-09.png, pharmnet_terms_2026-11-09.txt, pharmnet_terms_2026-11-09.png |
| 3 | MEDAlgérie | 4 | medal-dz.com, www.medal-dz.com | HTTP 404 on both hosts, no robots.txt (2026-11-09) | Terms page has no conditions; copyright notice (footer 2018) | MANUAL | manual | medalgerie_robots_2026-11-09.txt, medalgerie_www_robots_2026-11-09.txt, medalgerie_terms_2026-11-09.txt, medalgerie_footer_2026-11-09.txt |
| 4 | dzair-pharma | 4 | www.dzair-pharma.net, dzair-pharma.net | HTTP 200 on both hosts: `*` disallows /admin, /api/, /diff; named AI crawlers disallowed entirely (2026-11-09) | No terms page verified; privacy policy silent on reuse | MANUAL | manual | dzairpharma_robots_2026-11-09.txt, dzairpharma_nowww_robots_2026-11-09.txt, dzairpharma_privacy_2026-11-09.txt, dzairpharma_footer_2026-11-09.txt |
| 5 | ANPP RCP/leaflets | 1 | TODO | TODO | TODO | TODO | TODO | TODO |
| 6 | ANSM Thésaurus | 3 | TODO | TODO | TODO | TODO | TODO | TODO |
| 7 | DailyMed / EMA | 3 | TODO | TODO | TODO | TODO | TODO | TODO |

## Per-source detail

### 1. Ministry nomenclature
- Teacher's claim: list page forbids automation via robots.txt. **Not confirmed on 2026-11-09.**
- Date checked: 2026-11-09
- Pages we need: https://www.miph.gov.dz/fr/liste-des-medicaments-enregistres-en-algerie/ and the .xlsx at /fr/wp-content/uploads/2025/09/liste-des-medicaments-enrgistres-2025.xlsx
- robots.txt exact lines (both hosts):
  User-agent: *
  Disallow:
- Checker output: robots.txt of www.miph.gov.dz returned HTTP 200 (Yoast block: `User-agent: *`, empty `Disallow:`, sitemap https://miph.gov.dz/sitemap_index.xml); same result on miph.gov.dz. Checked 2026-11-09 (ministry_robots_2026-11-09.txt, ministry_nowww_robots_2026-11-09.txt). Empty Disallow means no paths are blocked for any bot; it is not a statement about reuse rights.
- Terms: no terms or legal page found in footer (screenshot saved). Reuse unverified.
- `license_notes`: Ministry of Pharmaceutical Industry list; no terms or legal page found 2026-11-09 (ministry_terms_2026-11-09.txt/.png); reuse conditions unverified; one file downloaded by hand; source and date recorded.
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

### 3. MEDAlgérie
- Teacher's claim: written/verified by a health professionals committee; no API/download; registration offered. **Not confirmed on 2026-11-09:** login is not required to view product pages, and no API or download was seen.
- Date checked: 2026-11-09
- Domain: medal-dz.com (footer links to www.medal-dz.com, checked separately). Pages tested: `/search.php?marque=doliprane&filter=Nom+commercial` and `/medicament.php?id=4277`
- robots.txt URL: https://medal-dz.com/robots.txt
- robots.txt result: HTTP 404, the site has no robots.txt (no rules, which is not permission)
- Checker output: both tested paths reported "allowed" only because no rules exist; no crawl-delay
- Checker on www host (https://www.medal-dz.com/robots.txt): HTTP 404, no robots.txt. Both tested paths reported "allowed" only because no rules exist; no crawl-delay. Same result as the non-www host.
- Terms page: "Conditions Générales d'Utilisation". It contains only a title and one sentence ("Medalgérie, la référence du médicament validé par les autorités de santé de référence."). No conditions on automation, reuse, registration or limits.
- Footer (exact): "2018 All Rights Reserved © MED Algérie". Last visible year: 2018. Copyright is claimed.
- Login: not required to view products. No message appeared after opening several pages.
- Site's own claim (unverified): content is validated by reference health authorities. Authority level stays 4.
- Decision: MANUAL. Reason: robots.txt returned 404 on both hosts (no rules, not permission). The terms page states no conditions, and the footer claims copyright, so reuse is unverified. Level 4, last visible year 2018. Small sample by hand only; no automation.
- `license_notes`: Copyright claimed by MED Algérie (footer 2018); terms page states no conditions; no robots.txt (404); reuse unverified; manual sample only.
- Open question for the teacher (via M1): medal-dz.com has no robots.txt, an empty terms page and a copyright notice. May we use a small manual sample, or should we drop it?

### 4. dzair-pharma
- Teacher's claim: independent search engine on the official nomenclature (DCI, ATC, equivalents, ANSM interactions); unofficial, informational; no full leaflet or posology. **Partly confirmed:** only DCI, brand, status, form, dosage, manufacturer, country, registration data were seen. ATC, equivalents and interactions not verified.
- Date checked: 2026-11-09
- Domains: www.dzair-pharma.net, dzair-pharma.net. Pages tested: `/recherche` and `/medicament/enregistrement/1475/pratima-am-5mg-10mg-comprime`
- robots.txt (both hosts, HTTP 200), exact rules for `User-Agent: *`: `Allow: /`, `Disallow: /admin`, `Disallow: /api/`, `Disallow: /diff`. Followed by separate blocks with `Disallow: /` for named bots including GPTBot, ChatGPT-User, OAI-SearchBot, CCBot, ClaudeBot, Claude-Web, anthropic-ai, Google-Extended, PerplexityBot, cohere-ai, Diffbot and others (full text in evidence file).
- Checker output: both tested paths "allowed" under `*`; no crawl-delay. This is not permission: see decision.
- Terms of use: no separate terms or legal page verified. Privacy policy (DwaDZ, last updated 22 Oct 2026) exists and says nothing on automation, copying or reuse of drug data; it states information is "à titre informatif" and not a diagnosis or prescription tool.
- Publisher: DwaDZ. Contact in privacy policy: admin@nomenclature-pharma.org
- Login: not required for drug pages.
- Data source claim: nomenclature reportedly from the MIPH list (not verified on the site). Site shows "last data update 2026-04-01, nomenclature April 2026" (as observed). Copyright year: not confirmed.
- Decision: MANUAL. Reason: owner's robots.txt explicitly excludes AI and data-collection crawlers, and our use is a RAG knowledge base. No automation, no `/api/`. At most a small manual sample after confirmation. Possibly DROPPED, since seen fields largely duplicate the ministry list.
- `license_notes`: Publisher DwaDZ; robots.txt blocks named AI crawlers; no terms found, privacy policy silent on reuse; reuse unverified; manual sample only, no /api/.
- Open question for the teacher (via M1): dzair-pharma.net blocks AI crawlers in robots.txt and states no reuse terms. Should we drop it, or contact the publisher (admin@nomenclature-pharma.org) to ask permission?

## Evidence index

| File | What it is | Date |
|---|---|---|
| ministry_robots_2026-11-09.txt | robots.txt of www.miph.gov.dz (HTTP 200, empty Disallow) | 2026-11-09 |
| ministry_nowww_robots_2026-11-09.txt | robots.txt of miph.gov.dz (HTTP 200, empty Disallow) | 2026-11-09 |
| ministry_terms_2026-11-09.png | Footer screenshot showing no terms page | 2026-11-09 |
| ministry_terms_2026-11-09.txt | Note: terms page URL not found | 2026-11-09 |
| pharmnet_robots_2026-11-09.txt | robots.txt of pharmnet-dz.com (HTTP 200) | 2026-11-09 |
| pharmnet_footer_2026-11-09.txt | Footer text (publisher, demo-interactions statement) | 2026-11-09 |
| pharmnet_footer_2026-11-09.png | Footer screenshot | 2026-11-09 |
| pharmnet_terms_2026-11-09.txt | Note: terms page URL not found | 2026-11-09 |
| pharmnet_terms_2026-11-09.png | Screenshot taken during the terms page check (see file) | 2026-11-09 |
| medalgerie_robots_2026-11-09.txt | robots.txt of medal-dz.com (HTTP 404) | 2026-11-09 |
| medalgerie_www_robots_2026-11-09.txt | robots.txt of www.medal-dz.com (HTTP 404) | 2026-11-09 |
| medalgerie_terms_2026-11-09.txt | Text of the CGU page | 2026-11-09 |
| medalgerie_footer_2026-11-09.txt | Footer text | 2026-11-09 |
| medalgerie_footer_2026-11-09.png | Footer screenshot | 2026-11-09 |
| dzairpharma_robots_2026-11-09.txt | robots.txt of www.dzair-pharma.net (HTTP 200) | 2026-11-09 |
| dzairpharma_nowww_robots_2026-11-09.txt | robots.txt of dzair-pharma.net (HTTP 200) | 2026-11-09 |
| dzairpharma_privacy_2026-11-09.txt | DwaDZ privacy policy text | 2026-11-09 |
| dzairpharma_privacy_2026-11-09.png | Screenshot of privacy policy | 2026-11-09 |
| dzairpharma_footer_2026-11-09.txt | Footer text | 2026-11-09 |
| dzairpharma_footer_2026-11-09.png | Footer screenshot | 2026-11-09 |