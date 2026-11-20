# Pharm'Net PDF Page Classification Evidence

**Date:** 2026-11-20  
**PyMuPDF version:** 1.28.2  
**Classification source:** `src/pharmeazor/convert/pdf.py`  
**Dataset:** 6 original Pharm'Net PDFs

## Summary

| Document | Pages | Text | Scan |
|---|---:|---:|---:|
| Augmentin enfant | 2 | 0 | 2 |
| Biopamox | 32 | 32 | 0 |
| Co-Norta | 1 | 1 | 0 |
| Doliprane 2.4 | 1 | 0 | 1 |
| Triatec | 1 | 0 | 1 |
| Aldactone | 1 | 0 | 1 |
| **Total** | **38** | **33** | **5** |

## Per-page measurements

| Document | Page | Non-whitespace characters | Image coverage | Visible text | Classification |
|---|---:|---:|---:|---|---|
| Augmentin enfant | 1 | 5906 | 100.00% | No | Scan |
| Augmentin enfant | 2 | 5198 | 100.00% | No | Scan |
| Biopamox | 1 | 1358 | 0.00% | Yes | Text |
| Biopamox | 2 | 1539 | 0.00% | Yes | Text |
| Biopamox | 3 | 1636 | 0.00% | Yes | Text |
| Biopamox | 4 | 1614 | 0.00% | Yes | Text |
| Biopamox | 5 | 1611 | 0.00% | Yes | Text |
| Biopamox | 6 | 1543 | 0.00% | Yes | Text |
| Biopamox | 7 | 1651 | 0.00% | Yes | Text |
| Biopamox | 8 | 1595 | 0.00% | Yes | Text |
| Biopamox | 9 | 1475 | 0.00% | Yes | Text |
| Biopamox | 10 | 1900 | 0.00% | Yes | Text |
| Biopamox | 11 | 1884 | 0.00% | Yes | Text |
| Biopamox | 12 | 1428 | 0.00% | Yes | Text |
| Biopamox | 13 | 1703 | 0.00% | Yes | Text |
| Biopamox | 14 | 1903 | 0.00% | Yes | Text |
| Biopamox | 15 | 1959 | 0.00% | Yes | Text |
| Biopamox | 16 | 1841 | 0.00% | Yes | Text |
| Biopamox | 17 | 1334 | 0.00% | Yes | Text |
| Biopamox | 18 | 1066 | 0.00% | Yes | Text |
| Biopamox | 19 | 922 | 0.00% | Yes | Text |
| Biopamox | 20 | 1552 | 0.00% | Yes | Text |
| Biopamox | 21 | 1512 | 0.00% | Yes | Text |
| Biopamox | 22 | 1465 | 0.00% | Yes | Text |
| Biopamox | 23 | 916 | 0.00% | Yes | Text |
| Biopamox | 24 | 1317 | 0.00% | Yes | Text |
| Biopamox | 25 | 1855 | 0.00% | Yes | Text |
| Biopamox | 26 | 1750 | 0.00% | Yes | Text |
| Biopamox | 27 | 1671 | 0.00% | Yes | Text |
| Biopamox | 28 | 1184 | 0.00% | Yes | Text |
| Biopamox | 29 | 1474 | 0.00% | Yes | Text |
| Biopamox | 30 | 1385 | 0.00% | Yes | Text |
| Biopamox | 31 | 1617 | 0.00% | Yes | Text |
| Biopamox | 32 | 1203 | 0.00% | Yes | Text |
| Co-Norta | 1 | 5766 | 0.29% | Yes | Text |
| Doliprane 2.4 | 1 | 11853 | 100.00% | No | Scan |
| Triatec | 1 | 540 | 100.00% | No | Scan |
| Aldactone | 1 | 6116 | 100.00% | No | Scan |

## Co-Norta explanation

Co-Norta is correctly classified as `Text`:

- Non-whitespace character count: **5766**, above `MIN_TEXT_CHARS = 30`.
- Image coverage: **0.29%**, below `MIN_PAGE_IMAGE_COVERAGE = 50%`.
- Visible text: **Yes**.

The small image does not justify classifying the page as a scan or routing it through OCR.

## Interpretation

The six-PDF sample contains 38 pages: 33 classified as text and 5 as scans. The scan pages contain substantial extracted text, but that text is invisible and the page image covers 100% of the page. This is consistent with scanned PDFs carrying hidden OCR text layers.

These measurements validate page classification behavior, not OCR transcription accuracy.
