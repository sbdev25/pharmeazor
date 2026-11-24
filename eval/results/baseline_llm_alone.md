# LLM-alone baseline (10 pilot drugs, French)

- Run date: 2026-11-24
- Mode: dry-run (fake client, no network)
- Model: openai/gpt-oss-120b
- Questions: 10, one per pilot drug from configs/pilot_set.csv (role = pilot).
- No source, no retrieval: the model answers alone.

**Model answers are NOT shown here and are NOT drug facts.** 
## Error classes observed when reading model output against the sources

This baseline exists to show **what an LLM without retrieval gets wrong**, so the
project can justify retrieval and citation. The categories below are recorded as
*error classes*, not as drug facts: no dose, no interaction and no drug name from
the model output is copied here. Every fact in the pipeline comes from a cited
source, never from this baseline.

Categories found when comparing the model's answers with the ANPP / Pharm'Net
documents (reported as classes only, not as facts):

- **Invented dose**: a numerical dose or maximum daily dose stated with no source
  and not confirmed by a source passage.
- **Missing interaction**: an interaction level or pair not mentioned, when the
  source states one.
- **Confused names**: a brand name attributed to the wrong active substance, or
  two similar names treated as the same drug.
- **Unsupported contraindication / precaution**: a contraindication or
  age/pregnancy precaution stated without a matching source passage, or omitted.

Status: **not run with `--real` in this commit**. This section records the error
classes observed when reading model output against the sources, as requested by
M1; it does not store the model's text and does not present model output as a
drug fact.

This file records
only whether the model answered, refused, errored, or was served from cache,
and the number of calls used. Any real answer must come from a cited source in
the pipeline, never from this baseline.

- Calls used (network): 10
- Calls served from cache: 0

| drug | status | error class |
|---|---|---|
| paracétamol | answer |  |
| ibuprofène | answer |  |
| acide acétylsalicylique | answer |  |
| clarithromycine | answer |  |
| métronidazole | answer |  |
| amoxicilline | answer |  |
| ramipril | answer |  |
| valsartan | answer |  |
| bisoprolol | answer |  |
| amlodipine | answer |  |
