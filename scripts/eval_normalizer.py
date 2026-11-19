import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pharmeazor.normalize.matcher import DrugMatcher  # noqa: E402
from pharmeazor.normalize.text import normalize  # noqa: E402

m = DrugMatcher(pd.read_csv(ROOT / "configs/drug_dictionary.csv", dtype=str, keep_default_na=False))
v = pd.read_csv(ROOT / "eval/name_variants.csv", dtype=str, keep_default_na=False)
rows = []
for r in v.itertuples():
    res = m.match(r.variant_text)
    amb = getattr(r, "is_ambiguous", "0") == "1"
    neg = r.variant_type == "not_found"
    if amb:
        ok, silent = res.status == "ambiguous", res.status == "match"
    elif neg:
        ok, silent = res.status == "not_found", res.status == "match"
    else:
        ok = res.status == "match" and normalize(r.expected_dci) in res.dcis
        silent = res.status == "match" and not ok
    rows.append({"type": r.variant_type, "ok": ok, "silent_error": silent})

t = (
    pd.DataFrame(rows)
    .groupby("type")
    .agg(n=("ok", "size"), correct=("ok", "sum"), silent_errors=("silent_error", "sum"))
)

t["accuracy"] = (t["correct"] / t["n"]).round(3)
total = pd.DataFrame(rows)
print(t.to_string())
print(
    "TOTAL",
    len(total),
    "accuracy",
    round(total.ok.mean(), 3),
    "silent errors",
    int(total.silent_error.sum()),
)
(ROOT / "eval/results").mkdir(parents=True, exist_ok=True)
(ROOT / "eval/results/normalizer_v1.md").write_text(
    "# Normalizer v1 results\n\n"
    "Dictionary built from the Août 2026 nomenclature.\n\n" + t.to_markdown(),
    encoding="utf-8",
)
