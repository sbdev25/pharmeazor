# Relevance filter: results

Hand labels: 64 pages from 10 Pharm'Net documents (relevant 62, not relevant 2, unreadable 0).

| | TP | FP | FN | TN | Precision | Recall |
|---|---|---|---|---|---|---|
| Filter | 62 | 0 | 0 | 2 | 100.0% | 100.0% |
| Baseline (everything relevant) | 62 | 2 | 0 | 0 | 96.9% | 100.0% |

Not relevant pages found by the filter: 2 of 2.
Excluded as unreadable: 0.
Text source per page: convert_pdf: 60, embedded text layer of a scan (no OCR): 4.

## Limits

- One annotator, 64 pages, one source (Pharm'Net), 10 documents.
- Only 2 not relevant pages exist in the sample, so precision and recall are close to the trivial baseline and say little.
- The length threshold was chosen after seeing these labels: the result is in-sample, not a held-out test.
- Scan pages use the text layer embedded in the PDF; OCR was not tested.

## Disagreements with the hand labels

None.
