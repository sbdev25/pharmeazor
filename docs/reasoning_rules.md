# Reasoning rules (v0)

Status: draft for M1 review. Date: 2026-12-04.
These rules contain no drug facts. They say how the system decides, not what a drug does.
Each rule has an id (R1 to R8) so that an answer `trace` can cite the rule it applied.

| Id | Rule | Check / code |
|---|---|---|
| R1 | **Hierarchy.** When two comparable sources differ, the source with the lower authority_level number wins (1 ANPP, 2 ministry, 3 ANSM/DailyMed/EMA, 4 Algerian professional sites). The answer states which source won and why. A lower-level source is never shown without its level. Two sources are comparable only if they share the same product and form, the same dose or dose condition, the same population and the same quantity (ceiling against ceiling, starting dose against starting dose). Otherwise the difference is a note, not a disagreement. | `authority_level` in `DocumentRecord`; `eval/disagreements.csv` (only comparable pairs are counted) |
| R2 | **"Source absente".** A drug or field is marked "source absente" only after a dated search of the source, with the date and the result kept. Without a recorded search the status is "not searched", never "absent". Nothing is completed from memory. | coverage table in `docs/`; dated copies in `docs/evidence/` |
| R3 | **No interaction found is not safe.** "No interaction found" is stated as "none found in the ingested sources", with the sources and version named. It is never written or displayed as "safe". An interaction is always shown with its level and source. | answer format (d) confidence and limits; ANSM version in `source_version`; chain refusal and wording check |
| R4 | **One supporting quote per claim.** Each claim in an answer carries its own verbatim quote, which must be a substring of the cited passage. A quote is never translated or paraphrased (English DailyMed quotes stay in English). A claim without a quote is rejected. | citation substring check in the answer chain (`answer/chain.py`); answer JSON contract in `docs/contract.md` |
| R5 | **Never merge two documents silently.** An answer that uses two documents says so, names both, and keeps their claims separate. Different product forms (for example topical against oral) are never presented as one fact. | `trace` field of the answer JSON (passages used); review of the 5 development questions |
| R6 | **Ambiguous names are flagged.** If a name can match several DCI, or near-identical brands, the system flags the ambiguity and does not guess. | `normalize/query_names` ambiguity flags; matcher cases `same_brand_several_dci` and `near_brand_diff_dci` |
| R7 | **Numbers are verified.** Every number in an answer (dose, duration, threshold) must appear in a cited passage after normalization. A number not found is blocked and flagged. The check fails closed. Known limit: it does not check what a number refers to, so a human reading is still needed. | `verify/number_check.py` (`check_numbers`) and its tests |
| R8 | **Out-of-scope refusal.** The system refuses to prescribe, diagnose, choose a treatment or give personal advice. A refusal sets `refusal` to a reason and leaves `answer` empty. | refusal path in `answer/chain.py`; refusal questions in `eval/questions.jsonl` |

## What these rules do not cover
- Whether a source is medically correct: no rule checks that.
- Disagreements between a number and its meaning (see R7 limit).
- Anything about drugs themselves: all drug content comes from ingested sources only.