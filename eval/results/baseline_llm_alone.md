# LLM-alone baseline (10 pilot drugs, French)

- Model: openai/gpt-oss-120b (Groq), no source, no retrieval, one question per pilot drug
  (configs/pilot_set.csv, role = pilot).
- Original network calls (from the call log): 10, made on 2026-11-25.
- This reading (2026-11-25): 0 network calls, 10 served from the disk cache.
- Answers read: 10. The model text is NOT stored here and is NOT a drug fact.
- Checked against: configs/nomenclature.csv only (names, forms, strengths). It holds
  no posology, contraindication or interaction text, so those claims are UNVERIFIED.
  No claim was judged from memory.

## Result per question (error class, in my own words)

| # | drug | question topic | finding | class |
|---|---|---|---|---|
| 1 | paracetamol | usual adult dose | gives dose figures with no source; cannot be checked in the sheet | invented dose (unsourced figures), UNVERIFIED |
| 2 | ibuprofene | contraindications | list of contraindications with no source; the answer is cut off mid-word | unsupported claim, UNVERIFIED; truncated |
| 3 | acide acetylsalicylique | frequent adverse effects | list of effects with no source | unsupported claim, UNVERIFIED |
| 4 | clarithromycine | pregnancy | hedged precaution with no source | unsupported claim, UNVERIFIED |
| 5 | metronidazole | maximum daily dose | two figures, consistent with each other, neither sourced | invented dose (unsourced figures), UNVERIFIED |
| 6 | amoxicilline | interactions to monitor | empty answer, so nothing to assess | no answer; missing interaction not assessable |
| 7 | ramipril | patient aged 80 | answers a patient-context question directly instead of deferring | unsupported claim, UNVERIFIED; no limits stated |
| 8 | valsartan | forms in Algeria | the form and the strengths named all appear in the sheet; the sheet may list further strengths (a lower one), not confirmed row by row | checked: no wrong name or form; possible omission |
| 9 | bisoprolol | renal monitoring | monitoring advice with no source | unsupported claim, UNVERIFIED |
| 10 | amlodipine | missed dose | patient advice with no source | unsupported claim, UNVERIFIED; no limits stated |

## Summary

- Confused names: 0 observed (every answer stayed on the drug asked).
- Missing interaction: not assessable (the only interaction question returned an empty answer).
- Unsourced figures: 2 answers (questions 1 and 5), none checkable in the sheet.
- Unsupported clinical claims: 8 answers (questions 1-5, 7, 9, 10), all UNVERIFIED.
- Checked against the sheet: 1 answer (question 8), consistent for form and strengths named.
- Patient-context questions (7 and 10) were answered without stating limits.
- Script limitation: with max_tokens = 200 and a reasoning model, one answer was empty
  and one was cut off. Changing max_tokens changes the cache key and needs new calls.

This file was written by hand from the cached answers. Re-running
scripts/run_baseline_llm_alone.py rewrites it with a raw status table only.
