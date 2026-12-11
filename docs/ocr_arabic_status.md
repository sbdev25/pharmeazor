# Arabic OCR status

Status: UNVERIFIED on real documents. Synthetic test only.

| Item | Value |
|---|---|
| Date | 2026-11-13 |
| Tesseract version | v5.5.3.20260724 |
| 'ara' pack present | yes |
| Font used | C:\Windows\Fonts\arial.ttf |
| tests/test_ocr.py::test_french_and_arabic_page | pass (13 passed, 0 skipped, with PHARMEAZOR_ARABIC_FONT set) |
| What the test asserts | "5 jours" found in normalized text; at least one character in U+0600-U+06FF returned |
| What the test does NOT assert | correct Arabic letters, Arabic-Indic digits, word order, confidence |
| Mean confidence (PageReport) | not checked |
| Arabic-Indic digits preserved | not checked |
| Word order logical, not reversed | not checked |
| Real Arabic scan tested | no (none available) |
| Conclusion | Tesseract returns Arabic-block characters on a synthetic page. Correctness on real leaflet scans is not shown. Never use Arabic OCR text as a drug fact without a human check. |