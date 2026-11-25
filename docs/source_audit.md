<!-- docs/source_audit.md -->
# Source audit (Week 1, reclassified in Week 2)

Owner: M2.

Rule (teacher, reply of 2026-11-14), applied to every source:

| Case | Situation | What we do |
|---|---|---|
| 1 | robots.txt or terms **forbid** automation | Manual collection, few documents; keep source, URL and date |
| 2 | **Nothing forbids** it | Limited, respectful automation (cache, 1-3 s delay, no heavy crawling), with a **dated copy of robots.txt and terms** in `docs/evidence/` and M1's review of any script first |
| 3 | Conditions **unclear** | Manual, minimal, study only; never republish; always show source and date |

A source is automated only if this file says so (case 2) with dated evidence merged on `develop`. Until then no collector makes a live HTTP request: collectors read files saved by hand. Missing terms mean unclear (case 3), not allowed. An open robots.txt is not permission.

Everything below is "verified" only if a date and an evidence file are given.

## Result of the reclassification

In Week 1 all 7 sources carried one label, MANUAL, without a reason. Under the three cases:

| Case | Sources |
|---|---|
| 1 (forbidden) | dzair-pharma |
| 2 (nothing forbids) | ANSM Thésaurus (no automation planned, see its section) |
| 3 (unclear) | Ministry nomenclature, Pharm'Net, MEDAlgérie, ANPP, DailyMed, EMA |

No source is AUTOMATED. `robots_status` stays `manual` for all sources.

Nomenclature sheets: the file clean_NOMENCLATURE.VERSION.AOUT_.2026-.xlsx has three sheets ("Nomenclature Aout 2026", "Non Renouvelés " and "Retraits"). Only the first sheet is parsed into configs/nomenclature.csv. Products listed in "Retraits" and "Non Renouvelés" are never shown as registered equivalents. We do not interpret these two sheets, and we do not interpret the `status` values (F, I) of the first sheet.

## Summary table

| # | Source | Authority | Domain(s) checked | robots.txt result | Terms result | Case | Decision | `robots_status` | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Ministry nomenclature | 2 | www.miph.gov.dz, miph.gov.dz | Empty Disallow, both hosts (2026-11-09) | No terms page found | 3 | MANUAL, minimal, study only | manual | ministry_robots_2026-11-09.txt, ministry_nowww_robots_2026-11-09.txt, ministry_terms_2026-11-09.png, ministry_terms_2026-11-09.txt |
| 2 | Pharm'Net | 4 | pharmnet-dz.com | `Allow: /`; only admin/account paths disallowed (2026-11-09) | No terms page found; private publisher; interactions stated to be demo data | 3 | MANUAL, small leaflet sample only; interactions never used | manual | pharmnet_robots_2026-11-09.txt, pharmnet_footer_2026-11-09.txt, pharmnet_footer_2026-11-09.png, pharmnet_terms_2026-11-09.txt, pharmnet_terms_2026-11-09.png |
| 3 | MEDAlgérie | 4 | medal-dz.com, www.medal-dz.com | HTTP 404 on both hosts, no robots.txt (2026-11-09) | Terms page has no conditions; copyright notice (footer 2018) | 3 | MANUAL, study only, no registration | manual | medalgerie_robots_2026-11-09.txt, medalgerie_www_robots_2026-11-09.txt, medalgerie_terms_2026-11-09.txt, medalgerie_footer_2026-11-09.txt |
| 4 | dzair-pharma | 4 | www.dzair-pharma.net, dzair-pharma.net | HTTP 200 on both hosts: `*` disallows /admin, /api/, /diff; named AI crawlers disallowed entirely (2026-11-09) | No terms page verified; privacy policy silent on reuse | 1 | MANUAL; no use without the teacher's agreement | manual | dzairpharma_robots_2026-11-09.txt, dzairpharma_nowww_robots_2026-11-09.txt, dzairpharma_privacy_2026-11-09.txt, dzairpharma_footer_2026-11-09.txt |
| 5 | ANPP RCP/leaflets | 1 | anpp.dz, www.anpp.dz, rcp.anpp.dz | HTTP 200 on all three hosts: rcp.anpp.dz empty `Disallow:`; anpp.dz and www.anpp.dz `Disallow: /wp-admin/` only (2026-11-10) | No terms or legal link found in footers on 2026-11-10 and 2026-11-15; both footers say all rights reserved | 3 | MANUAL, minimal, study only | manual | anpp_robots_2026-11-10.txt, anpp_www_robots_2026-11-10.txt, anpp_rcp_robots_2026-11-10.txt, anpp_rcp_footer_2026-11-10.png, anpp_sample_2026-11-10.txt, anpp_terms_2026-11-15.txt, anpp_search_tests_2026-11-15.txt |
| 6 | ANSM Thésaurus | 3 | ansm.sante.fr, www.ansm.sante.fr | HTTP 200 on both hosts: `User-agent: *`, `Allow: /` (2026-11-10) | Legal notice states reuse conditions (CRPA, no alteration, source and date); see detail | 2 | Manual download of one PDF, parsed offline; no automation planned | manual | ansm_robots_2026-11-10.txt, ansm_www_robots_2026-11-10.txt, ansm_thesaurus_page_2026-11-10.png, ansm_legal_2026-11-10.png, ansm_linkedin_2026-11-10.txt |
| 7a | DailyMed | 3 | dailymed.nlm.nih.gov, [www.dailymed.nlm.nih.gov](https://www.dailymed.nlm.nih.gov), [www.nlm.nih.gov](https://www.nlm.nih.gov) | DailyMed: root /robots.txt redirects (302) to an HTML page, no standard robots.txt; a file at /dailymed/robots.txt states `Disallow: /archives/` (non-standard location). [www.nlm.nih.gov](https://www.nlm.nih.gov): HTTP 200, tested paths not disallowed (2026-11-10) | DailyMed: NLM Web Policies, non-government content may be protected; see detail | 3 | MANUAL, small sample only | manual | dailymed_robots_2026-11-10.txt, dailymed_www_robots_2026-11-10.txt, dailymed_robots_subpath_2026-11-10.txt, dailymed_robots_subpath_2026-11-10.png, dailymed_note_2026-11-10.txt, dailymed_page_2026-11-10.png, dailymed_terms_2026-11-10.png, nlm_robots_2026-11-10.txt |
| 7b | EMA | 3 | ema.europa.eu, [www.ema.europa.eu](https://www.ema.europa.eu) | EMA (both hosts, identical): HTTP 200, tested paths not disallowed (2026-11-10) | EMA: legal notice allows reproduction with acknowledgement, excludes third-party content; see detail | 3 | MANUAL, small sample only | manual | ema_robots_2026-11-10.txt, ema_www_robots_2026-11-10.txt, ema_note_2026-11-10.txt, ema_page_2026-11-10.png, ema_terms_2026-11-10.png |

## Per-source detail

### 1. Ministry nomenclature
- Teacher's claim: list page forbids automation via robots.txt. **Not confirmed on 2026-11-09.**
- Date checked: 2026-11-09
- Page of the current file: not recorded. The previous file came from https://www.miph.gov.dz/fr/liste-des-medicaments-enregistres-en-algerie/ (2025 file, 560 rows, SHA-256 8783a79f0b39d13391371fadfb597c5be35230c5bca417dea13ab929d7118e48, not the full nomenclature, superseded).
- Current file (downloaded by hand by M2; PROVENANCE.txt records 2026-11-18; first save possibly 2026-11-09, unverified): https://www.miph.gov.dz/fr/wp-content/uploads/2026/09/clean_NOMENCLATURE.VERSION.AOUT_.2026-.xlsx, national nomenclature at 31 August 2026, 1,252,820 bytes, SHA-256 950617aaf9fc1417be4fd9624a7f880c6aa753d91cbfa8d903a9646969c65dee. Details: data/raw/nomenclature/PROVENANCE.txt.
- robots.txt exact lines (both hosts):
  User-agent: *
  Disallow:
- Checker output: robots.txt of www.miph.gov.dz returned HTTP 200 (Yoast block: `User-agent: *`, empty `Disallow:`, sitemap https://miph.gov.dz/sitemap_index.xml); same result on miph.gov.dz. Checked 2026-11-09 (ministry_robots_2026-11-09.txt, ministry_nowww_robots_2026-11-09.txt). Empty Disallow means no paths are blocked for any bot; it is not a statement about reuse rights.
- Terms: no terms or legal page found in footer (screenshot saved). Reuse unverified.
- `license_notes`: Ministry of Pharmaceutical Industry list; no terms or legal page found 2026-11-09 (ministry_terms_2026-11-09.txt/.png) nor 2026-11-20 (miph_terms_2026-11-20.txt); reuse conditions unverified; one file downloaded by hand (national nomenclature at 31 August 2026, download date recorded as 2026-11-18, first save possibly 2026-11-09, unverified); source and date recorded.
- **Case 3 (conditions unclear).** robots.txt blocked nothing on 2026-11-09 and no terms page was found, so we cannot say that nothing forbids automation. Decision: MANUAL, minimal, study only, never republish. The robots.txt and terms evidence is dated 2026-11-09; robots.txt on www.miph.gov.dz was checked again on 2026-11-20 (same text; miph_robots_2026-11-20.txt) and no terms page was found (miph_terms_2026-11-20.txt). The file downloaded by hand is the name-normalization backbone (configs/nomenclature.csv, rebuilt from the 2026-08 file by the new parser: 5425 rows, first sheet only).
- Open question for the teacher (via M1): "The project file says the ministry's robots.txt forbids automated access, but on 2026-11-09 it did not on either host for the list page and the .xlsx. Which page did you mean, and may we reuse the list in the project?" (still unanswered)

### 2. Pharm'Net
- Teacher's claim: figures from 2017, terms not stated. **Terms still not found on 2026-11-09.**
- Date checked: 2026-11-09
- Domain: pharmnet-dz.com. Pages tested: /recherche.aspx and one drug page
- robots.txt exact lines: `User-agent: *`, `Allow: /`, and `Disallow:` for /administration, /admin-utilisateurs, /admin-comptes, /admin-publicites, /admin-devis-labo, /mon-profil, /notifications, /tableau-de-bord, /connexion
- Checker output: both tested paths allowed; no crawl-delay
- Terms: no terms page found. Login not required for product pages.
- Footer statements (site's own claims, unverified): published by SARL E-SAHTI; "connecté à la base officielle (nomenclature juillet 2026)"; interactions are "un jeu de démonstration" and do not replace the reference thesaurus.
- Teacher's reply of 2026-11-14: small manual leaflet samples are accepted; excluding the demo interactions is accepted.
- **Case 3 (conditions unclear).** robots.txt allows the tested pages, but no terms were found, the publisher is a private company, and reuse is unverified. Decision: MANUAL, small leaflet sample only, saved by hand outside Git with a manifest row each. Level 4. **Never use its interactions.**
- `license_notes`: Private publisher (SARL E-SAHTI); no terms page found 2026-11-09, reuse unverified; site says interactions are demo data; manual sample only.
- Open question for the teacher (via M1): none left for Pharm'Net. The teacher's three-case rule of 2026-11-14 answers the automation question: with "no terms found" the evidence is unclear, so Pharm'Net, the ministry list and ANPP stay manual (case 3).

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
- **Case 3 (conditions unclear).** No robots.txt (404, no rules, not permission), a terms page without conditions, and a copyright notice. Decision: MANUAL, study only, never republish. **Do not register** until the teacher answers. Level 4, last visible year 2018.
- `license_notes`: Copyright claimed by MED Algérie (footer 2018); terms page states no conditions; no robots.txt (404); reuse unverified; manual sample only.
- Open question for the teacher (via M1): medal-dz.com has no robots.txt, an empty terms page and a copyright notice. May we use a small manual sample, and may we register for one, or should we drop it? (still unanswered)

### 4. dzair-pharma
- Teacher's claim: independent search engine on the official nomenclature (DCI, ATC, equivalents, ANSM interactions); unofficial, informational; no full leaflet or posology. **Partly confirmed:** only DCI, brand, status, form, dosage, manufacturer, country, registration data were seen. ATC, equivalents and interactions not verified.
- Date checked: 2026-11-09
- Domains: www.dzair-pharma.net, dzair-pharma.net. Pages tested: `/recherche` and `/medicament/enregistrement/1475/pratima-am-5mg-10mg-comprime`
- robots.txt (both hosts, HTTP 200), exact rules for `User-Agent: *`: `Allow: /`, `Disallow: /admin`, `Disallow: /api/`, `Disallow: /diff`. Followed by separate blocks with `Disallow: /` for named bots including GPTBot, ChatGPT-User, OAI-SearchBot, CCBot, ClaudeBot, Claude-Web, anthropic-ai, Google-Extended, PerplexityBot, cohere-ai, Diffbot and others (full text in evidence file).
- Checker output: both tested paths "allowed" under `*`; no crawl-delay. This is not permission: see decision.
- Terms of use: no separate terms or legal page verified. Privacy policy (DwaDZ, last updated 22 Oct 2026; see dzairpharma_privacy_2026-11-09.png) exists and says nothing on automation, copying or reuse of drug data; it states information is "à titre informatif" and not a diagnosis or prescription tool.
- Publisher: DwaDZ. Contact in privacy policy: admin@nomenclature-pharma.org
- Login: not required for drug pages.
- Data source claim: nomenclature reportedly from the MIPH list (not verified on the site). Site shows "last data update 2026-04-01, nomenclature April 2026" (as observed; see dzairpharma_footer_2026-11-09.png). Copyright year: not confirmed.
- Teammate report (not verified by M2, date not recorded): the site's search suggestions use `/api/search/suggest`, under the disallowed `/api/`; not used.
- **Case 1 (forbidden).** The owner's robots.txt explicitly excludes AI and data-collection crawlers and `/api/`, and our use is a RAG knowledge base. No automation, no `/api/`. Decision: MANUAL. We keep the stricter position from Week 1: we do not collect or use it unless the teacher agrees. Possibly DROPPED, since the fields seen largely duplicate the ministry list.
- `license_notes`: Publisher DwaDZ; robots.txt blocks named AI crawlers; no terms found, privacy policy silent on reuse; reuse unverified; manual sample only, no /api/.
- Open question for the teacher (via M1): dzair-pharma.net: robots.txt explicitly disallows many AI crawlers (GPTBot, ClaudeBot, Claude-Web, anthropic-ai, Google-Extended, PerplexityBot, and others) and /api/, and no terms are stated. Our project builds a RAG knowledge base. We will not collect or use it unless you agree. Should we drop it, or ask the publisher (admin@nomenclature-pharma.org) for written permission? (still unanswered)

### 5. ANPP RCP/leaflets
- Teacher's claim: official validated RCPs and leaflets via the agency's RCP search; coverage and access to be checked by us; priority source when available. **Partly confirmed on 2026-11-10:** a search platform exists at rcp.anpp.dz, no login prompt was seen, and searches returned results (see below). Official status of the site is per the teacher's table; we did not verify it independently.
- Date checked: 2026-11-10 (robots.txt, first footer check, 3-document sample); 2026-11-15 (footers again, search tests, 17 documents opened).
- Domains: anpp.dz and www.anpp.dz (main site), rcp.anpp.dz (RCP platform, separate subdomain). Reached from https://anpp.dz/fr/ via Services en ligne -> RCP -> Rechercher.
- Pages tested by the checker: `/fr/` on anpp.dz and www.anpp.dz; `/` and one PDF path on rcp.anpp.dz (see the PDF in the manual sample).
- robots.txt exact lines:
  - rcp.anpp.dz (HTTP 200): `User-agent: *`, `Disallow:` (empty)
  - anpp.dz and www.anpp.dz (HTTP 200, same text): `User-agent: *`, `Disallow: /wp-admin/`, `Allow: /wp-admin/admin-ajax.php`, `Sitemap: https://anpp.dz/wp-sitemap.xml`
- Checker output: all tested paths "allowed by robots.txt" on all three hosts; no crawl-delay stated. This is not permission: see terms.
- Terms: no terms or legal link found in the footer of anpp.dz or of rcp.anpp.dz on 2026-11-10 (anpp_rcp_footer_2026-11-10.png for rcp.anpp.dz) and again on 2026-11-15 (anpp_terms_2026-11-15.txt). Footers seen on 2026-11-15: rcp.anpp.dz "© 2025 RCP. All Rights Reserved."; anpp.dz "Copyright © 2026 ANPP. All Rights Reserved". Reuse conditions unverified.
- Login: no login prompt, CAPTCHA or rate-limit message seen on 2026-11-10 or 2026-11-15.
- Search behaviour (observed by hand): the page URL stays `https://rcp.anpp.dz/?utm_source=` after a search. Each result has a "Voir le RCP" button that opens a PDF with its own direct URL (`https://rcp.anpp.dz/storage/rcp-pdfs/<lab>/<id>.pdf`).
- Hand tests of 2026-11-15 (full log in anpp_search_tests_2026-11-15.txt; findings in docs/anpp_finding.md): 7 of the 10 pilot drugs found, 3 not found (0 results for the queries listed; this does not mean the drug is unregistered); 17 unique RCP documents, all with selectable text, no scan seen. Their titles read "RESUME DES CARACTERISTIQUES DU PRODUIT". Uppercase DCI queries returned results where lowercase returned 0 (cause not established). Files are kept outside Git.
- Manual sample of 2026-11-10 (anpp_sample_2026-11-10.txt): DOLIPRANE (propharmal-spa, 7 pages), ASPIRINE (biopharm-spa, 17 pages), MAXILASE (propharmal-spa, 5 pages); all with selectable text.
- **Case 3 (conditions unclear).** robots.txt blocks nothing relevant, but no terms were found and both sites claim all rights reserved, so reuse is unverified. Level 1 is our highest-priority source, so we do not risk automation without a written answer. Decision: MANUAL, minimal, study only, never republish, always show source and date. To move to case 2 we need the teacher's answer, fresh dated copies of robots.txt and terms merged in `docs/evidence/`, and M1's review of any collector before it runs.
- `license_notes`: ANPP (anpp.dz, rcp.anpp.dz); robots.txt allows all paths on rcp.anpp.dz; no terms or legal link found 2026-11-10 and 2026-11-15; footers claim all rights reserved; reuse conditions unverified; manual collection only, minimal, no bulk download.
- Open question for the teacher (via M1): rcp.anpp.dz has no robots.txt restrictions and no stated terms, and both ANPP sites say all rights reserved. May we automate a limited, polite collection (about 10 drugs, 1-3 s delay, cached) for the project, or should we collect by hand only? Is ANPP the official validating source you meant? (still unanswered)

### 6. ANSM Thésaurus
- Teacher's claim: ANSM interaction table in 4 levels (France); foreign source, complement only. **Partly confirmed on 2026-11-10:** a Thésaurus PDF exists on ansm.sante.fr. Format seen: PDF only; no spreadsheet, open data or API confirmed.
- Date checked: 2026-11-10
- Domains: ansm.sante.fr, www.ansm.sante.fr. Pages tested by the checker: `/page/mentions-legales` and the main Thésaurus PDF path.
- Files (as noted by hand): main Thésaurus PDF `https://ansm.sante.fr/uploads/2023/09/15/20230915-thesaurus-interactions-medicamenteuses-septembre-2023.pdf` (downloaded by hand, 2.71 MB, 263 pages, selectable text; stored outside git); differential PDF `https://ansm.sante.fr/uploads/2024/01/18/20230915-thesaurus-differentiel-septembre-2023.pdf`; class index PDF `https://ansm.sante.fr/uploads/2023/09/15/20230915-thesaurus-index-des-classes-septembre-2023.pdf` (the last two not opened).
- How reached: by using the search bar of the ANSM site (ansm.sante.fr), which led to a page with the files, then direct download (observed by hand, 2026-11-10). Exact click path not recorded.
- Version: 15 septembre 2023.
- robots.txt exact lines (both hosts, HTTP 200): `User-agent: *`, `Allow: /`.
- Checker output: all tested paths "allowed by robots.txt"; no crawl-delay.
- Terms (legal notice, https://ansm.sante.fr/page/mentions-legales, read by hand): information is made available by ANSM and protected by copyright; reuse must respect articles L. 321-1 ff. of the CRPA; information must not be altered, its meaning not distorted, and its source and date of last update must be mentioned (art. L. 322-1 CRPA). Full text in ansm_legal_2026-11-10.png.
- Login: not required to download the files (observed).
- Update status: the PDF's introduction states that exhaustive interaction information depends on consulting the medicine's RCP in addition to the Thésaurus. An ANSM LinkedIn post (read by hand 2026-11-10; post URL recorded 2026-11-20: https://www.linkedin.com/posts/th%C3%A9saurus-des-interactions-m%C3%A9dicamenteuses-share-7491513178405707776-6KFb/; post date not read, about 7 August 2026, derived from the post ID) states that updating of the Thésaurus is ended, that the version of 15 September 2023 is the last one, that up-to-date interaction information is in each RCP and leaflet, and that discrepancies between the Thésaurus and RCPs were reported over time. Not verified on a page of ansm.sante.fr.
- Teacher's reply of 2026-11-14: the 2023 version is usable if the version date stays visible.
- **Case 2 (nothing forbids automation), with stated reuse conditions.** robots.txt allows all paths, and the legal notice does not forbid automated access; it sets clear conditions on reuse (no alteration, source and date shown). Dated robots.txt copies exist (2026-11-10); the legal notice copy is a screenshot (ansm_legal_2026-11-10.png), and a text copy can be added. **No automation is planned or needed:** the Thésaurus is one PDF, downloaded by hand and parsed offline. Any collector would need M1's review first. Level 3, complement only. Every answer using it must show the version date (September 2023), not present it as current.
- `license_notes`: ANSM Thésaurus, version 15 Sept 2023; ANSM legal notice (CRPA L. 321-1 ff.): no alteration, source and date of last update must be stated; original wording preserved; manual download 2026-11-10; no bulk collection.
- Open question for the teacher (via M1): ANSM's legal notice allows reuse if information is not altered and source and date are cited. Does our use (parsing the table into rows and quoting passages in answers) satisfy it?

### 7a. DailyMed (US, NLM)
- Teacher's claim: US official leaflets; check reuse conditions; leaflets differ between countries. **Partly confirmed on 2026-11-10:** an HTML label page with PDF/XML links exists (example tested by hand: tramadol tablet, update date Nov 3, 2026); nothing downloaded.
- Date checked: 2026-11-10
- Domains: dailymed.nlm.nih.gov, www.dailymed.nlm.nih.gov, www.nlm.nih.gov (policies page). Pages: `/dailymed/`, one drugInfo.cfm label page, `/web_policies.html`.
- robots.txt, host root (both hosts): `/robots.txt` answers HTTP 302 to `/dailymed/index.cfm` (HTML, text/html). No standard robots.txt is served at the root; the saved files `dailymed_robots_2026-11-10.txt` and `dailymed_www_robots_2026-11-10.txt` contain that HTML page, no `User-agent`/`Disallow` lines. The first tool version reported "allowed" only because no rules were parsed.
- robots.txt, non-standard location: `/dailymed/robots.txt` (HTTP 200, no redirect, Content-Type text/html) contains `User-agent: *` and `Disallow: /archives/` (dailymed_robots_subpath_2026-11-10.txt, .png). Compliant crawlers read only the root file, so this is a note, not permission. Whether it applies to `/dailymed/archives/` is not confirmed. Our planned paths do not start with `/archives/`.
- robots.txt, www.nlm.nih.gov: HTTP 200, `/web_policies.html` not disallowed (nlm_robots_2026-11-10.txt). This file does not govern dailymed.nlm.nih.gov.
- Terms (NLM Web Policies, https://www.nlm.nih.gov/web_policies.html, read by hand): US government works are not copyrighted and may be freely used in the U.S.; non-government content may be protected; the user must determine and satisfy any restrictions (dailymed_terms_2026-11-10.png).
- DailyMed's own statement: labels are submitted to the FDA by companies; the database is not a complete listing of FDA-regulated labeling. Reuse per label is therefore not settled.
- API (https://dailymed.nlm.nih.gov/dailymed/app-support-web-services.cfm, v2, XML/JSON, GET, no login indicated): we do NOT use it.
- Network note: some tool runs failed with a transient connection error from our machine (WinError 10051, connect timeout) and succeeded on retry; not a statement about the site.
- **Case 3 (conditions unclear).** No standard robots.txt at the root, an unexplained non-standard robots file, terms say third-party content may be protected, and labels come from companies. Decision: MANUAL, small sample only. Level 3, complement only, never a substitute for the Algerian source. May become case 2 if the teacher confirms the reuse of company labels.
- `license_notes`: NLM/DailyMed; US government works not copyrighted per NLM Web Policies but third-party (company) content may be protected; no standard robots.txt (root redirects); non-standard file disallows /archives/; manual sample only 2026-11-10.
- Open question for the teacher (via M1): DailyMed labels are submitted by companies and NLM says non-government content may be protected. May we use a small manual sample of labels, citing source and date?
- Manual sample of 2026-11-20 (M2): 14 US labels (`doc_type` leaflet, format pdf-text, level 3) listed in `data/manual/manifest_dailymed.csv`, `source_version` = date printed in each PDF. Search by hand on https://dailymed.nlm.nih.gov/dailymed/ with the filter "Human Drugs" (log: `dailymed_search_tests_2026-11-20.txt`). The four OTC labels (paracetamol, aspirin x2, ibuprofen) are marked "US OTC Drug Facts label" in `notes`. Scratch-DB dry run: `new=14 duplicate=0 failed=0`, then `new=0 duplicate=14 failed=0`. HOLD: 14 rows, not ingested into the real database (the dry run was on a scratch database).
- Robots re-check of 2026-11-20: `https://dailymed.nlm.nih.gov/robots.txt` returned an HTML page, not a plain robots.txt (see `dailymed_terms_2026-11-20.txt`). Classification unchanged: case 3, manual, study only.
- Out of scope, not ingested: the two topical metronidazole gels, and the labels removed from the first list of 28.

### 7b. EMA (EU)
- Teacher's claim: EU official leaflets; check reuse conditions. **Partly confirmed on 2026-11-10:** an example page https://www.ema.europa.eu/en/medicines/human/EPAR/ozempic (HTML, product information PDF 1.34 MB, public summary PDF) and an Excel data download page exist; nothing downloaded.
- Date checked: 2026-11-10
- Domains: ema.europa.eu, www.ema.europa.eu. Pages: `/en/medicines`, the Ozempic EPAR page, `/en/about-us/about-website/legal-notice`.
- robots.txt (HTTP 200 on both hosts, content identical after excluding header lines, compared 2026-11-10): `User-agent: *` with Disallow rules including `/search/`, `/admin/`, `/core/`, `/user/...`; a `Sitemap:` line; no Crawl-delay. The three tested paths are not disallowed. Not permission.
- Legal notice (read by hand): reproduction allowed, commercial or not, if EMA is acknowledged as source; does not apply to third-party content (ema_terms_2026-11-10.png).
- API (api.pms.ema.europa.eu): OAuth2 registration required, beta; its terms say not for business use. We never use it and create no account.
- Coverage: EMA covers only centrally evaluated medicines.
- Re-checked by hand on 2026-11-21 (ema_robots_2026-11-21.txt, ema_legal_2026-11-21.txt/.png). robots.txt of https://www.ema.europa.eu/en/robots.txt: `User-agent: *` with Disallow rules including `/search/` and `/index.php/search/`; no Crawl-delay; the copy contains no rule naming `/en/medicines/` or `/en/documents/`. The site search is therefore closed to robots, and our searches were typed by hand in the browser. Legal notice (https://www.ema.europa.eu/en/about-us/about-website/legal-notice, full page text copied by hand): documents may be reproduced and distributed, totally or in part, for non-commercial and commercial purposes, if EMA is acknowledged as the source in each copy; citations are allowed with the source; this does not apply to content supplied by third parties; the notice asks that a citation list the URL and the month and year of access; the disclaimer says the information is not necessarily comprehensive, complete, accurate or up to date and that the officially adopted text prevails in case of disagreement. The notice text contains no statement on automated access.
- Hand sample of 2026-11-21 (log: ema_search_tests_2026-11-21.txt; manifests: manifest_ema_hold.csv, manifest_ema_combinations.csv): the 10 pilot drugs and 2 reserves were searched by INN, in French and English spelling, and every result was checked for its INN field. Plain-substance documents: ibuprofène only, 2 EPAR product information PDFs (Vlustozik, Pedea; therapeutic area on the EMA page: Ductus Arteriosus, Patent; the indication in the SmPC must be checked before use for general ibuprofen questions). Team decision: these two documents are out of the pilot scope and are not ingested (HOLD; scope IV, premature newborns, patent ductus arteriosus, as noted in manifest_ema_hold.csv). Combination documents: amlodipine; valsartan, 3 PDFs (Dafiro, Copalia, Exforge), not plain-substance documents. No result matching the INN for the other drugs (see the log); the only match for azithromycine was an Article 31 referral document, which was not saved. 5 PDFs in total, level 3, saved outside Git.
- **Case 3 (conditions unclear).** The legal notice allows reproduction with acknowledgement but excludes third-party content, and we cannot tell from the evidence whether the product information we need counts as third-party content. Coverage is partial and leaflets differ by country. Decision: MANUAL, small sample only. Level 3, complement only. May become case 2 if the teacher confirms the reuse.
- `license_notes`: EMA legal notice: reproduction allowed with EMA acknowledged as source, excludes third-party content; robots.txt (2026-11-10) did not disallow the three tested paths and (2026-11-21) disallows /search/; centrally authorised medicines only; manual sample of 5 documents saved by hand 2026-11-21 (legal notice and robots.txt re-read that day); no API, no account.
- Open question for the teacher (via M1): EMA's legal notice permits reuse with acknowledgement. May we use a small manual sample of EPAR product information for the few of our 40 drugs it covers, citing source and date?
- Any answer built on an EMA document names the European Medicines Agency as the source, gives the URL and the month and year of access (as the notice asks), and says that the text is a European product information that can differ from the Algerian one and that the officially adopted text prevails over an online copy.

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
| anpp_robots_2026-11-10.txt | robots.txt of anpp.dz (HTTP 200, Disallow /wp-admin/ only) | 2026-11-10 |
| anpp_www_robots_2026-11-10.txt | robots.txt of www.anpp.dz (HTTP 200, same text) | 2026-11-10 |
| anpp_rcp_robots_2026-11-10.txt | robots.txt of rcp.anpp.dz (HTTP 200, empty Disallow) | 2026-11-10 |
| anpp_searchpage_2026-11-10.png | Screenshot of the rcp.anpp.dz search page | 2026-11-10 |
| anpp_result_2026-11-10.png | Screenshot of a results list with "Voir le RCP" buttons | 2026-11-10 |
| anpp_rcp_footer_2026-11-10.png | Screenshot of the rcp.anpp.dz footer | 2026-11-10 |
| anpp_sample_2026-11-10.txt | Hand-recorded data of 3 documents opened manually | 2026-11-10 |
| anpp_terms_2026-11-15.txt | Footer texts of anpp.dz and rcp.anpp.dz, no terms link found | 2026-11-15 |
| anpp_search_tests_2026-11-15.txt | Log of the hand-typed searches on rcp.anpp.dz (pilot drugs and reserves) | 2026-11-15 |
| ansm_robots_2026-11-10.txt | robots.txt of ansm.sante.fr (HTTP 200, Allow: /) | 2026-11-10 |
| ansm_www_robots_2026-11-10.txt | robots.txt of www.ansm.sante.fr (HTTP 200, Allow: /) | 2026-11-10 |
| ansm_thesaurus_page_2026-11-10.png | Screenshot of the Thésaurus page | 2026-11-10 |
| ansm_legal_2026-11-10.png | Screenshot of the legal notice | 2026-11-10 |
| ansm_linkedin_2026-11-10.txt | Text of the ANSM LinkedIn post on the end of Thésaurus updates (URL and date noted inside) | 2026-11-10 |
| dailymed_robots_2026-11-10.txt | Tool output for dailymed.nlm.nih.gov/robots.txt: 302 to HTML home page, no rules (full page stored, 79 KB) | 2026-11-10 |
| dailymed_www_robots_2026-11-10.txt | Same for www.dailymed.nlm.nih.gov | 2026-11-10 |
| dailymed_robots_subpath_2026-11-10.txt | /dailymed/robots.txt: `Disallow: /archives/` (one GET) | 2026-11-10 |
| dailymed_robots_subpath_2026-11-10.png | Browser screenshot of /dailymed/robots.txt | 2026-11-10 |
| dailymed_note_2026-11-10.txt | M2 observation note on DailyMed | 2026-11-10 |
| dailymed_page_2026-11-10.png | Screenshot of DailyMed page | 2026-11-10 |
| dailymed_terms_2026-11-10.png | Screenshot of NLM terms | 2026-11-10 |
| dailymed_search_tests_2026-11-20.txt | Manual DailyMed search log (filter Human Drugs), selection and save notes | 2026-11-20 |
| dailymed_terms_2026-11-20.txt | Reading note of NLM web policies and robots.txt re-check | 2026-11-20 |
| nlm_data_terms_2026-11-20.txt | Reading note (not a copy) of the NLM Terms and Conditions page for downloaded NLM data (FTP/download); a different page from the DailyMed web policies, kept for context, no NLM data file downloaded | 2026-11-20 |
| web_policies_2026-11-20.png | Screenshot of the NLM Terms and Conditions page (nlm.nih.gov/databases/download/terms_and_conditions.html), as described by M2; the file name says web_policies but the page shown is the data-download terms page (date taken from the file name) | 2026-11-20 |
| nlm_robots_2026-11-10.txt | robots.txt of www.nlm.nih.gov (HTTP 200) | 2026-11-10 |
| ema_robots_2026-11-10.txt | robots.txt of ema.europa.eu (HTTP 200) | 2026-11-10 |
| ema_www_robots_2026-11-10.txt | robots.txt of www.ema.europa.eu (HTTP 200, same rules) | 2026-11-10 |
| ema_note_2026-11-10.txt | M2 observation note on EMA | 2026-11-10 |
| ema_page_2026-11-10.png | Screenshot of EMA page | 2026-11-10 |
| ema_terms_2026-11-10.png | Screenshot of EMA legal notice | 2026-11-10 |
| ema_robots_2026-11-21.txt | robots.txt of www.ema.europa.eu/en, copied by hand (Disallow /search/ among others) | 2026-11-21 |
| ema_legal_2026-11-21.txt | Full text of the EMA legal notice, copied by hand | 2026-11-21 |
| ema_legal_2026-11-21.png | Screenshot of the EMA legal notice | 2026-11-21 |
| ema_search_tests_2026-11-21.txt | Log of the hand searches on the EMA site (pilot drugs and reserves, French and English spelling) | 2026-11-21 |