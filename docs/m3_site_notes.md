# docs/m3_site_notes.md
# Notes by M3: manual study of Algerian pro sites
# Date started: 2026-11-09. All observations made by hand in a browser.

## How to fill this in
Copy facts exactly as seen. Write "unknown" instead of guessing.

---

## 1. dzair-pharma.net
Study date: 2026-11-10. Manual browsing only. No automated request made.

### Audit status
- Decision from M2: PENDING. No automated collection.

### Access and compliance
- Terms/legal page: none found (checked 2026-11-10).
- robots.txt (read 2026-11-10): "User-Agent: *  Allow: /", Disallow: /admin, /api/, /diff. Canonical host: www.dzair-pharma.net.
- robots.txt explicitly Disallows "/" for named AI crawlers (GPTBot, ChatGPT-User, OAI-SearchBot, ClaudeBot, Claude-Web, anthropic-ai, Google-Extended, PerplexityBot, CCBot, Bytespider, among others) and SEO crawlers (SemrushBot, AhrefsBot). Clear signal: the site does not want its data collected for AI systems.
- Our project feeds an LLM (Gemini): decision for M2/teacher. No workaround, no UA change.
- Sitemap: https://www.dzair-pharma.net/sitemap-index.xml, listing 3 sitemaps (sitemap/0.xml, 1.xml, 2.xml). Content not yet checked.

### Site structure
- Search page URL: https://www.dzair-pharma.net/recherche?q=<term> (address bar changes, GET).
- Typing in the search box makes the browser call /api/search/suggest?q=<term> (GET). This path is under the disallowed /api/: NOT to be called by any script.

## 2. MEDAlgérie
- Audit decision from M2: (pending)
- Home URL: 
- Search URL pattern (example for "paracetamol"): 
- Detail page URL pattern (example): 
- Search type (GET link / form POST / JavaScript XHR):
- Content visible in View Source? (yes / no / partly):
- Login or registration needed? (yes / no):
- Terms/legal page URL:
- Sentence(s) about automated access/reuse (verbatim, with date read):
- robots.txt seen in browser? (yes / no, and first lines if yes):
- Kind of content on a detail page (e.g. DCI, ATC, equivalents, interactions): 
- Content to drop (prices, ads, etc.):
- Sample files saved: data/samples/dzair_pharma/

## 3. Pharm'Net (pharmnet-dz.com)
Study date: 2026-11-09. All observations made manually in a browser (Firefox DevTools). No automated request was made.

### Audit status
- Decision from M2: PENDING. No automated collection until the decision is "automated".

### Access and compliance
- Terms/legal page: none found (checked 2026-11-09). Only "Contact" (infos@pharmnet-dz.com) and "À propos" pages exist.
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
- M2: automated / manual / dropped for Pharm'Net?
- M2: does nomenclature.csv contain an ID matching code_barre?
- To verify: Rcp/<code_barre>.pdf pattern, meaning of "type" (GE), notice coverage on a larger sample.

---

## Summary for M1/M2 (fill at end of D2)
| Site | Looks scrapable? | Login needed? | Terms say about automation | Main risk |
|---|---|---|---|---|