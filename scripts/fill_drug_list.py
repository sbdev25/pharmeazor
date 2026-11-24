"""Fill the 2 nomenclature columns of configs/drug_list.csv from the matcher output."""

import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pharmeazor.normalize.dictionary import read_drug_list  # noqa: E402

MATCH = ROOT / "docs/drug_list_nomenclature_match.csv"
DRUGS = ROOT / "configs/drug_list.csv"


def shorten(remark: str) -> str:
    """Shorten the long literal-match remark; other remarks are kept as they are."""
    remark = remark.replace("name present in the sheet (ATC not checked)", "ATC not checked")
    return re.sub(
        r"also appears inside (\d+) longer entries \(not counted; first \d+ listed\)",
        r"also in \1 longer entries (not counted)",
        remark,
    )


m = pd.read_csv(MATCH, dtype=str, keep_default_na=False, comment="#").set_index("drug_no")
dl, sep, enc = read_drug_list(DRUGS)

for i in range(len(dl)):
    n = str(dl.iloc[i, 0]).strip()
    if n not in m.index:
        continue
    row = m.loc[n]
    dl.iloc[i, 4] = row["status"]  # yes / to verify / no
    dl.iloc[i, 5] = shorten(row["remark"])

dl.to_csv(DRUGS, sep=sep, index=False, encoding=enc)
print(dl.iloc[:, [0, 2, 4]].to_string())
print(f"\nWrote {len(dl)} rows to {DRUGS}")
