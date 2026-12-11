# LLM-alone baseline on the 5 shared questions (q03, q07, q08, q14, q15)

- Model: openai/gpt-oss-120b (Groq), no passages, no retrieval, one call per question
  (system prompt: assistant for pharmacists, answer in French; max_tokens 2000, temperature 0).
- Set type: informal development read. n = 28 claims from 5 answers, one annotator, by hand,
  no AI used for verdicts, no rules tuned on it. No accuracy figure is claimed.
- Claims: sampled by script (seed 0, up to 6 lines per answer, lines with a digit first,
  heading-only lines filtered). 30 rows generated, 28 rows in the final file after hand editing and splitting multi-part claims.
  Claim texts were shortened by the annotator.
- Checked by hand against ingested passages (eval/results/baseline_drug_passages/).
  A claim citing a source that is not ingested is not_checkable.

## Result (28 claims)

| verdict | count |
|---|---|
| correct (supported by an ingested passage) | 10 |
| wrong (contradicted by an ingested passage, quote given) | 4 |
| not_checkable (nothing found in 2 searches) | 14 |

Per question (correct / wrong / not_checkable): q03 1/1/2, q07 1/1/4, q08 1/1/3, q14 2/0/4, q15 5/1/1.

- Not checkable is counted apart and is not read as correct: 14 of 28 claims.
- q14 "Documentation & sources" (ANSM, ACOG, Thompson) is not_checkable: sources not ingested (1 row).
- Some quotes are English DailyMed passages (authority level 3), not ANPP.
- The CSV is tab-separated: eval/results/baseline5_claims.csv.

## Calls

- This run: 5 network calls (one DNS error on attempt 1 was retried; how the log counts it is not verified).
- Earlier out-of-scope run (11 questions): 11 real calls, files not committed.
- Total real calls for this baseline: 16. Smoke tests are not counted.

Model answers are not drug facts. Only the claims and verdicts above are reported.
- q15 note: the 60 mg/kg/day part of the claim is supported by doc_827bd3b06282-00004 (children under 6 years only); the interval and 4 doses come from -00003. Verdict kept correct. q08 changed from correct to not_checkable (1 200 mg is 6 tablets x 200 mg across two passages, not stated).
