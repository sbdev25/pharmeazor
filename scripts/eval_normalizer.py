"""Evaluate the matcher on eval/name_variants.csv and write eval/results/normalizer_v1.md.

Command: python scripts/eval_normalizer.py
"""

import hashlib
import sys
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pharmeazor.normalize.matcher import DrugMatcher  # noqa: E402
from pharmeazor.normalize.text import normalize  # noqa: E402

DICTIONARY = ROOT / "configs/drug_dictionary.csv"
VARIANTS = ROOT / "eval/name_variants.csv"
OUT = ROOT / "eval/results/normalizer_v1.md"
COMMAND = "python scripts/eval_normalizer.py"
PREVIOUS = (
    "81 / 91 correct, 0 silent errors (reported, not re-run; "
    "matcher before the longer-form and digit rules)"
)
OUTCOMES = ["correct", "flagged", "silent_errors"]

LEGEND = """## Legend

- **correct**: the matcher gave the expected outcome. Exact DCI, exact brand, case/accent
  and typo variants: status `match` where the expected DCI is among the matched DCIs.
  Ambiguous variants
  (`is_ambiguous = 1`): status `ambiguous`, meaning the matcher flagged the name instead of
  guessing. `not_found` variants: status `not_found`.
- **flagged**: the matcher did not return a certain match and did not give the expected
  outcome (for example `ambiguous` or `not_found` where a match was expected, or
  `not_found` where `ambiguous` was expected). A safe miss: nobody is misled.
- **silent_errors**: status `match` where the expected DCI is not among the matched DCIs, or
  `match` where `ambiguous` or
  `not_found` was expected. A wrong result presented as certain. This is the number that
  matters in a drug-safety setting.
- On every row: n = correct + flagged + silent_errors. accuracy = correct / n."""


VARIANTS_NOTE = """## How eval/name_variants.csv was built

- Written by M3: 91 rows (55 on pilot drugs). The expected DCI of each row comes from
  configs/nomenclature.csv (the ministry sheet), never from memory.
- Checked against the 2026-08 nomenclature table: 1060 source rows examined, 0 mismatches."""


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reason(res) -> str:
    if res.status == "not_found":
        return "no dictionary text above the fuzzy cutoff"
    if res.status == "ambiguous":
        return f"flagged ambiguous ({res.kind}): " + ", ".join(res.candidates[:3])
    return "matched " + ", ".join(res.dcis)


def evaluate(m: DrugMatcher, v: pd.DataFrame) -> pd.DataFrame:
    records = []
    for r in v.itertuples():
        res = m.match(r.variant_text)
        if r.is_ambiguous == "1":
            expected, ok = "ambiguous", res.status == "ambiguous"
        elif r.variant_type == "not_found":
            expected, ok = "not_found", res.status == "not_found"
        else:
            want = normalize(r.expected_dci)
            expected, ok = f"match {want}", res.status == "match" and want in res.dcis
        outcome = "correct" if ok else "silent_errors" if res.status == "match" else "flagged"
        got = res.status + (f" ({res.kind})" if res.kind else "")
        records.append(
            {
                "query": r.variant_text,
                "type": r.variant_type,
                "pilot": r.in_pilot == "1",
                "ambiguous_variant": r.is_ambiguous == "1",
                "expected": expected,
                "got": got,
                "reason": reason(res),
                "note": r.notes,
                "outcome": outcome,
            }
        )
    return pd.DataFrame(records)


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    t = pd.crosstab(df["type"], df["outcome"]).reindex(columns=OUTCOMES, fill_value=0)
    t.insert(0, "n", t.sum(axis=1))
    t.loc["TOTAL"] = t.sum()
    t = t.astype(int)
    assert (t["n"] == t[OUTCOMES].sum(axis=1)).all()
    t["accuracy"] = (t["correct"] / t["n"]).round(3)
    return t


def main() -> None:
    dictionary = pd.read_csv(DICTIONARY, dtype=str, keep_default_na=False)
    v = pd.read_csv(VARIANTS, dtype=str, keep_default_na=False)
    m = DrugMatcher(dictionary)
    df = evaluate(m, v)
    total, pilot = summarize(df), summarize(df[df["pilot"]])
    failing = df[df["ambiguous_variant"] & (df["outcome"] != "correct")]
    fail_table = failing[["query", "expected", "got", "reason", "note"]]
    versions = ", ".join(sorted(dictionary["nomenclature_version"].unique()))
    shas = ", ".join(sorted(dictionary["nomenclature_sha"].unique()))
    lines = [
        "# Normalizer results",
        "",
        f"- Run date: {date.today().isoformat()}",
        f"- Command: `{COMMAND}`",
        f"- Matcher: cutoff {m.cutoff:g}, margin {m.margin:g}; rules: exact text, "
        "longer forms (`salt_or_longer_form`), equal digits (`digit_mismatch`), fuzzy.",
        f"- Dictionary: configs/drug_dictionary.csv, {len(dictionary)} rows; "
        f"nomenclature {versions}, source sha256 (first 12) {shas}.",
        f"- Variants: eval/name_variants.csv, {len(v)} rows ({int(df['pilot'].sum())} pilot rows), "
        f"sha256 {sha256_of(VARIANTS)}.",
        f"- Previous run: {PREVIOUS}.",
        "",
        LEGEND,
        "",
        VARIANTS_NOTE,
        "",
        f"## All variants ({len(df)} rows)",
        "",
        total.to_markdown(),
        "",
        f"## Pilot rows only ({int(df['pilot'].sum())} rows, in_pilot = 1)",
        "",
        pilot.to_markdown(),
        "",
        f"## Ambiguous variants not handled as expected ({len(fail_table)})",
        "",
        fail_table.to_markdown(index=False) if len(fail_table) else "None.",
        "",
    ]
    text = "\n".join(lines)
    print(text)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
