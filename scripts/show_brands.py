import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pharmeazor.normalize.text import normalize  # noqa: E402

nom = pd.read_csv(ROOT / "configs/nomenclature.csv", dtype=str, keep_default_na=False)
cols = [
    "source_sheet_row",
    "brand",
    "dci",
    "form",
    "dosage",
    "holder",
    "registration_date_initial",
    "registration_date_final",
    "type",
    "status",
]
for q in sys.argv[1:]:
    qn = normalize(q)
    hit = nom[
        (nom["dci"].map(normalize).str.contains(qn, regex=False))
        | (nom["brand"].map(normalize) == qn)
    ]
    print(f"\n=== {q}: {len(hit)} rows ===")
    print(hit[cols].head(25).to_string(index=False))
