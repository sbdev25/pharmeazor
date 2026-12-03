"""Run the matcher ONCE on M2's sealed 30 held-out variants.

Command: python scripts/eval_normalizer_heldout.py
Rows with an empty expected_dci are not scored (reported apart).
No rule or threshold may be changed after seeing this result.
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
VARIANTS = ROOT / "eval/heldout_variants_m2.csv"
OUT = ROOT / "eval/results/normalizer_heldout30.md"
OUTCOMES = ["correct", "flagged", "silent_errors"]


def judge(res, behavior: str, expected: str) -> str:
    if not expected:
        return "unscored"
    if behavior == "flag":
        ok = res.status == "ambiguous"
    else:
        ok = res.status == "match" and normalize(expected) in res.dcis
    if ok:
        return "correct"
    return "silent_errors" if res.status == "match" else "flagged"


def main() -> None:
    dictionary = pd.read_csv(DICTIONARY, dtype=str, keep_default_na=False)
    v = pd.read_csv(VARIANTS, dtype=str, keep_default_na=False)
    m = DrugMatcher(dictionary)
    recs = []
    for r in v.itertuples():
        res = m.match(r.variant)
        got = res.status + (f" ({res.kind})" if res.kind else "")
        recs.append(
            {
                "variant": r.variant,
                "type": r.type,
                "wanted": r.expected_behavior,
                "expected_dci": r.expected_dci or "(empty)",
                "got": got,
                "matched": ", ".join(res.dcis),
                "outcome": judge(res, r.expected_behavior, r.expected_dci),
            }
        )
    df = pd.DataFrame(recs)
    scored = df[df["outcome"] != "unscored"]
    t = pd.crosstab(scored["type"], scored["outcome"])
    t = t.reindex(columns=OUTCOMES, fill_value=0)
    t.insert(0, "n", t.sum(axis=1))
    t.loc["TOTAL"] = t.sum()
    t = t.astype(int)
    t["accuracy"] = (t["correct"] / t["n"]).round(3)
    sha = hashlib.sha256(VARIANTS.read_bytes()).hexdigest()
    n_un = int((df["outcome"] == "unscored").sum())
    lines = [
        "# Normalizer on M2's sealed 30 held-out variants",
        "",
        f"- Run date: {date.today().isoformat()} (run once, nothing tuned after)",
        "- Command: `python scripts/eval_normalizer_heldout.py`",
        f"- Variants: eval/heldout_variants_m2.csv, {len(df)} rows, sha256 {sha}",
        f"- Set type: held-out (written by M2, who does not tune the matcher). n scored = "
        f"{len(scored)}, n unscored = {n_un} (empty expected_dci).",
        "- Rule: resolve = status match and expected DCI in matched DCIs; "
        "flag = status ambiguous.",
        "- Reported apart from the 91 development variants (accuracy 0.901).",
        "",
        "## Scored rows",
        "",
        t.to_markdown(),
        "",
        "## Every row",
        "",
        df.to_markdown(index=False),
        "",
    ]
    text = "\n".join(lines)
    print(text)
    OUT.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
