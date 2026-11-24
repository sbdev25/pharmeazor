# LLM-alone baseline (10 pilot drugs, French)

- Run date: 2026-11-24
- Mode: dry-run (fake client, no network)
- Model: openai/gpt-oss-120b
- Questions: 10, one per pilot drug from configs/pilot_set.csv (role = pilot).
- No source, no retrieval: the model answers alone.

**Model answers are NOT shown here and are NOT drug facts.** This file records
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
