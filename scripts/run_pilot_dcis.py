"""Run the pilot DCIs, exactly as spelled in configs/drug_list.csv, through the matcher.

Command: python scripts/run_pilot_dcis.py
Prints, and saves in eval/results/pilot_dcis.md, status, kind and candidates for each DCI.
An ATC code is never returned.
"""

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pharmeazor.normalize.dictionary import read_drug_list  # noqa: E402
from pharmeazor.normalize.matcher import DrugMatcher  # noqa: E402
from pharmeazor.normalize.text import normalize  # noqa: E402

PILOT = [
    "paracétamol",
    "ibuprofène",
    "acide acétylsalicylique",
    "clarithromycine",
    "métronidazole",
    "amoxicilline",
    "ramipril",
    "valsartan",
    "bisoprolol",
    "amlodipine",
]

dl, _, _ = read_drug_list(ROOT / "configs/drug_list.csv")
spelled = {normalize(x): x for x in dl.iloc[:, 2]}
dictionary = pd.read_csv(ROOT / "configs/drug_dictionary.csv", dtype=str, keep_default_na=False)
m = DrugMatcher(dictionary)

lines = [
    "# Pilot DCIs through the matcher",
    "",
    "Command: `python scripts/run_pilot_dcis.py`. DCIs are used exactly as spelled in "
    f"configs/drug_list.csv. Matcher: cutoff {m.cutoff:g}, margin {m.margin:g}. "
    "No ATC code is ever returned.",
    "",
    "| DCI as spelled | status | kind | DCI found | candidates |",
    "|---|---|---|---|---|",
]
for name in PILOT:
    dci = spelled.get(normalize(name))
    if dci is None:
        lines.append(f"| {name} | not in drug_list.csv | | | |")
        continue
    res = m.match(dci)
    more = f" (+{res.n_candidates - 6} more)" if res.n_candidates > 6 else ""
    found = "; ".join(res.dcis[:3])
    cands = "; ".join(res.candidates[:6]) + more
    lines.append(f"| {dci} | {res.status} | {res.kind} | {found} | {cands} |")

text = "\n".join(lines) + "\n"
print(text)
(ROOT / "eval/results").mkdir(parents=True, exist_ok=True)
(ROOT / "eval/results/pilot_dcis.md").write_text(text, encoding="utf-8", newline="\n")
