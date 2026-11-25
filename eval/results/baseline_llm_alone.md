# LLM-alone baseline (10 pilot drugs, French)

**Status: the baseline is NOT done.** Only a dry run was executed (fake client, no
network, no model output). `--real` has not been run, so no model answer has been
read against any source and no error has been observed.

- Run date of the dry run: 2026-11-24
- Mode: dry-run (fake client, no network)
- Model that `--real` would use: openai/gpt-oss-120b (Groq)
- Questions: 10, one per pilot drug from configs/pilot_set.csv (role = pilot).
- No source, no retrieval: the model would answer alone.
- Calls to the model (network): 0
- Simulated calls in the dry run: 10
- Calls served from cache: 0

The dry run only checks that the script, the pilot list and the output file work.
It produces no per-drug result worth reporting, so no table is given here.

**Model answers are NOT shown here and are NOT drug facts.** Any real answer must
come from a cited source in the pipeline, never from this baseline.

## Expected error classes (not observed, --real not run)

These are the classes of error the baseline is meant to look for once `--real` is
run and its answers are read against the sources. They are expectations, not
findings. No dose, interaction or drug name is copied from any model output.

- **Invented dose**: a numerical dose or maximum daily dose with no source passage.
- **Missing interaction**: an interaction level or pair not mentioned although a
  source states one.
- **Confused names**: a brand attributed to the wrong active substance, or two
  similar names treated as the same drug.
- **Unsupported claim**: a contraindication or an age/pregnancy precaution stated
  without a matching source passage.

## To do

- Run `python scripts/run_baseline_llm_alone.py --real` (10 calls, cached).
- Read each answer against the sources held; mark anything that cannot be checked
  as UNVERIFIED.
- Record per question the error class, the real call count and the cache hits.
