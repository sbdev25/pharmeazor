# docs/m3_site_notes.md
# Notes by M3: manual study of Algerian pro sites
# Date started: 2026-11-09. All observations made by hand in a browser.

## How to fill this in
Copy facts exactly as seen. Write "unknown" instead of guessing.

---

## 1. dzair-pharma.net
Study date: 2026-11-10 (robots.txt, sitemaps). Drug page source checked: 2026-11-12. Manual browsing only. No automated request made.

### Audit status
- Decision: MANUAL: no collection and no use of its data (M2 audit summary, 2026-11-12).

### Access and compliance
- Terms/legal page: none found (checked 2026-11-10).
- robots.txt (read 2026-11-10): "User-Agent: *  Allow: /", Disallow: /admin, /api/, /diff. Canonical host: www.dzair-pharma.net.
- robots.txt explicitly Disallows "/" for named AI crawlers (GPTBot, ChatGPT-User, OAI-SearchBot, ClaudeBot, Claude-Web, anthropic-ai, Google-Extended, PerplexityBot, CCBot, Bytespider, among others) and SEO crawlers (SemrushBot, AhrefsBot). Clear signal: the site does not want its data collected for AI systems.
- Our project feeds an LLM (openai/gpt-oss-120b via Groq): decision for M2/teacher. No workaround, no User-Agent change.
- Sitemap index: https://www.dzair-pharma.net/sitemap-index.xml. Number of sitemaps listed: TO RE-CHECK (first note said 3, but sitemap/3.xml and 4.xml also exist).

### Site structure
- Search page: https://www.dzair-pharma.net/recherche?q=<term> (GET, address bar changes).
- Typing in the search box makes the browser call /api/search/suggest?q=<term> (GET). This path is under the disallowed /api/: NOT to be called by any script.
- sitemap/0.xml: public section pages only (/recherche, /medicaments, /laboratoires, /substitution, /alertes, /veille, /demandes, /garde, /outils, /graphe and /graphe/demo/...).
- sitemap/1.xml: "pharmacie de garde" pages per wilaya (FR and /ar/). Not relevant to the project.
- sitemap/2.xml: content not checked yet.
- sitemap/3.xml: individual drug pages, pattern /medicament/enregistrement/<id>/<slug> (first IDs seen: 1, 2, 3).
- sitemap/4.xml: Arabic versions /ar/medicament/enregistrement/<id>/<slug> (IDs seen: 1897 to 1899).
- Total number of drug pages: unknown.
- "enregistrement" in the URL: appears in the page's route as a dynamic segment named "source" (value "enregistrement"). Meaning beyond that: unknown.
- robots.txt does not disallow /medicament/, but the explicit AI-crawler blocks remain. M2 decision: MANUAL, never automated (robots.txt blocks named AI crawlers and /api/).
- Site brand: "DwaDZ".

### Drug page study: id 2, CETIRIPEX 10 mg (view-source, 2026-11-12)
- "Indications" appears 6 times in the source: all in <meta> tags (description, og:description, twitter:description) and the same three repeated inside a Next.js script. None in the page body. It is SEO text only.
- The page body IS in the initial HTML (server-rendered): tables Identification, Conditionnement, Fabricant, Dates & Enregistrement. Not an empty JS shell.
- Fields present: DCI, brand name, registration number, product code, ATC (value seen on site, not used), product type (Générique), manufacturing origin, form, route, dosage, packaging, list, prescription (HOP), stability, laboratory, registration date, end-of-validity date, nomenclature year, source version ("Aout 2026"), list of other drugs with the same DCI.
- NO leaflet sections (no indications, contraindications, posology, adverse effects). The page itself states that the MIPH nomenclature publishes neither posology nor adverse effects.
- Page props show interactions: null and rcp: false for this drug. Other drugs not checked.
- External link "Chercher le RCP (ANPP)" points to https://rcp.anpp.dz/ (useful for M2's ANPP investigation).
- Login: none visible on this page.
- Footer statements: "moteur de recherche indépendant" on MIPH nomenclature data; "n'est pas le site officiel"; "Données à titre informatif uniquement. Consultez toujours les sources officielles". Source link: miph.gov.dz. Google AdSense ads present.
- Data-quality flag: page shows "Médicament actif" while end-of-validity date is 2023-12-04 (the page itself says to verify renewal).
- Site claims its data comes from the MIPH nomenclature (the site's own statement, not verified by us).

### Conclusion so far
- For this drug, the site mirrors nomenclature fields only. It adds no leaflet text. Authority level 4 (secondary, unofficial).
- Aligned with M2's decision: no collection, no use of its data. Nomenclature data should come from the MIPH file M2 downloads.

## 2. MEDAlgérie (medal-dz.com)
Study date: 2026-11-12. All observations made manually in a browser. No automated request made.

### Audit status
- Decision: MANUAL (M2 audit summary email, received 2026-11-12). Final AUTOMATED status needs the teacher's answer and an AUTOMATED row in docs/source_audit.md.
- No automated collection. Parsers only OFFLINE on pages saved by hand.

### Access and compliance
- Home URL: https://medal-dz.com/ (accessible without login).
- Terms page: https://medal-dz.com/conditions.php ("Conditions Générales d'Utilisation"), viewed 2026-11-12. The page shows a single sentence: "Medalgérie, la référence du médicament validé par les autorités de santé de référence." (site's own claim, not verified by us). No text on automated access, scraping, data reuse or copyright was seen.
- robots.txt: https://medal-dz.com/robots.txt returns "404 Not Found" ("The requested URL was not found on this server."), checked 2026-11-12 23:35. Absence of robots.txt is NOT permission.
- Crawling permissions: unknown.
- Registration: offered ("Inscrivez-vous", "S'identifier" buttons). Not done. Decision for M2/team (account terms may restrict collection).

### Site structure (manual observation)
- Search bar available without login. Filters: DCI, commercial name, class/subclass, laboratory; also dosage and form.
- Navigation: Accueil, Présentation, Nos Services, Actualités, Contact.
- Page type seen: .php pages (e.g. conditions.php).
- Search URL pattern, request type (GET/POST/XHR), and content in view-source: unknown (not checked).

### Drug detail pages
- Login or registration required to see drug details. Not inspected. No attempt to bypass authentication.
- Detail URL pattern and content: unknown.

### Conclusion so far
- Public part: homepage and search interface only. Drug details are behind login, so no sample pages can be saved without an account.
- Source stays MANUAL. Nothing to parse offline until M2/team decide about registration.

## 3. Pharm'Net (pharmnet-dz.com)
Study date: 2026-11-09. All observations made manually in a browser (Firefox DevTools). No automated request was made.

### Audit status
- Decision: MANUAL (M2 audit summary email, received 2026-11-12). No automated collection. Final AUTOMATED status needs the teacher's answer and an AUTOMATED row in docs/source_audit.md.
- M2 confirmed: do not use Pharm'Net's interactions (the site says they are demo data).


### Access and compliance
- Terms/legal page: none found (checked 2026-11-09 and again 2026-11-14). Only "Contact" (infos@pharmnet-dz.com) and "À propos" pages exist. 2026-11-14 recheck (logged out, manual browsing): sidebar has no CGU / Mentions légales / Confidentialité link; the bottom of the catalogue page has one line of plain text (no links) saying the interactions are a demonstration set. Evidence: 2 screenshots taken 2026-11-14 14:34 and 14:35, kept outside git (location to confirm with M2). "No terms page" is NOT permission (M2).
- robots.txt (read 2026-11-09): "User-agent: *  Allow: /". Disallow only on private/admin paths (/administration, /admin-*, /mon-profil, /notifications, /tableau-de-bord, /connexion). /notice/ and /m-* are NOT disallowed. No Crawl-delay.
- robots.txt covers pharmnet-dz.com only, not the supabase.co backend.
- sitemap.xml: 7 public URLs only (home and public sections). No drug pages (/m-*), no notice files. The site publishes no public list of drug IDs.
- "À propos" page describes the platform as informative; it does not sell drugs.

### Site structure
- Front page HTML is an empty JS shell (#rail, #view): content is rendered client-side. HTML parsing (BeautifulSoup) is not applicable.
- Search: typing a term triggers a POST "rechercher" to a Supabase backend (json response). The address bar does not change.
- Direct calls to the Supabase API: NOT made and not planned unless M2 explicitly authorizes. No API key copied or stored.
- Header claims: "Base Supabase — nomenclature officielle", "Nomenclature nationale · 30 juillet 2026" (site's own statement, not verified).

### Content seen
- Search result fields (1 example, CETADOL EXTRA): id, nom_commercial, dci_code, dci, forme, dosage, laboratoire, type, nb_equivalents, score.
- Detail page (example m-2630, spelling as on site): DCI, pharmacological class, laboratory, packaging, registration code, origin, distribution circuit, status, price (not filled), links "Notice (PDF)" and "RCP (PDF)", therapeutic equivalents (11 products sharing DCI code 03B081).
- dci_code appears to be a national grouping/registration code (same 03B081 appears in the registration code and the equivalents block). It is NOT ATC. Meaning of "type" (e.g. "GE"): to verify.
- Source typos kept as-is (e.g. "comrpime").
- Interactions: reserved to registered health professionals (Order number verification). Not accessed, not to be bypassed.
- Site footer states the interactions shown are a demonstration dataset ("jeu de démonstration"). NOT usable as an interaction source. Interactions must come from ANSM (M4).
- The "DCI" field can hold a composite string for combined products (e.g. id 283 lists two substances joined with "EXPRIME EN" and "/"): to flag for M5 (name normalization).
- Observations dated 2026-11-09 and 2026-11-10.

### URL patterns (from page code; only the notice URL for 2630 was verified by hand)
- Detail page: /m-<code_barre>-<slug>
- Notice PDF: notice/<code_barre>.pdf (verified: https://pharmnet-dz.com/notice/2630.pdf opens)
- RCP PDF: Rcp/<code_barre>.pdf (to verify)
- Image: img/<code_barre>.png (to verify)

### Manual sample (3 products)
| ID  | Product (as on site) | DCI (as on site) | Notice PDF | RCP PDF |
|-----|----------------------|------------------|-----------|---------|
| 283 | amoclan-8-1-100mg-12-5mg-ml-poudre-pour-suspension-buvable-enfant-et-nourrisson (from URL slug) | AMOXICILLINE TRIHYDRATEE EXPRIME EN AMOXICILLINE/ACIDE CLAVULANIQUE POTASSIQUE EXPRIME EN ACIDE CLAVULANIQUE | not available | not available |
| 2630 | Doliprane comrpime 1000MG boîte de 08 | PARACETAMOL | available | not available |
| 927 | neupren-600mg-comprime-pellicule-b-30 (from URL slug) | IBUPROFENE | not available | not available |
- Paracetamol search returned 10+ products; only one had a notice PDF.

### Notice PDF (id 2630)
- Text is selectable (not a scanned PDF): no OCR needed. Written in French and Arabic.
- Checked on one file only.

### Conclusions (small sample, do not generalize)
- Leaflet coverage looks low (1/3 sampled). Pharm'Net is mainly a nomenclature + equivalents source.
- Not reliable for the "3 sources with leaflets" criterion unless better coverage is shown.
- A list of code_barre values cannot be obtained without the Supabase backend. Options: collect IDs by hand for the target drugs only; ask M2 whether the ministry nomenclature.csv contains a matching ID.
- Written permission could be requested from the site (via M2/M1) if automated collection is wanted.

### Open questions
- M2 decision: MANUAL (audit summary email, 2026-11-12). Done.
- M2: nomenclature.csv has no code_barre column; matching by registration code is unverified.
- To verify: Rcp/<code_barre>.pdf pattern, meaning of "type" (GE), notice coverage on a larger sample.
- All checks above are manual only (browser). No scripts against the site (M2 decision).

---

## Summary for M1/M2
| Site | Looks scrapable? | Login needed? | Terms say about automation | Main risk |
|---|---|---|---|---|
| Pharm'Net | No (JS shell, Supabase backend) | Only for interactions | No terms page found | Interactions are demo data: never use |
| dzair-pharma | No (decision: MANUAL) | No | No terms page; robots.txt blocks named AI crawlers and /api/ | Unofficial; no leaflet text |
| MEDAlgérie | No (details behind login) | Yes, for drug details | Terms page has one sentence, nothing on automation; no robots.txt (404) | Account terms unknown |