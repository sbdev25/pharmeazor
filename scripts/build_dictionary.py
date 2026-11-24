import sys
from pathlib import Path

import numpy as np
import pandas as pd
from rapidfuzz.distance import Levenshtein
from rapidfuzz.process import cdist

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pharmeazor.normalize.dictionary import classify_dci, read_drug_list  # noqa: E402
from pharmeazor.normalize.text import normalize  # noqa: E402

nom = pd.read_csv(ROOT / "configs/nomenclature.csv", dtype=str, keep_default_na=False)
dl, _, _ = read_drug_list(ROOT / "configs/drug_list.csv")
drugs = [(r.iloc[0], normalize(r.iloc[2])) for _, r in dl.iterrows()]

d = pd.DataFrame(
    {
        "source_sheet_row": nom["source_sheet_row"],
        "brand": nom["brand"],
        "brand_norm": nom["brand"].map(normalize),
        "dci": nom["dci"],
        "dci_norm": nom["dci"].map(normalize),
        "form": nom["form"],
        "dosage": nom["dosage"],
        "status_raw": nom["status"],
        "nomenclature_version": nom["source_sheet"],
        "nomenclature_sha": nom["source_sha256"].str[:12],
    }
)
d["is_combination"] = d["dci_norm"].str.contains(r"\+|/", regex=True).astype(int)


def scope(dci_norm: str) -> str:
    hits = [n for n, dn in drugs if classify_dci(dn, dci_norm) in ("exact", "salt")]
    return ";".join(hits)


cache = {u: scope(u) for u in d["dci_norm"].unique()}
d["in_scope_drug_n"] = d["dci_norm"].map(cache)
d["atc_code"] = ""  # unconfirmed: never filled from this file
d.to_csv(ROOT / "configs/drug_dictionary.csv", index=False, encoding="utf-8-sig")

# ambiguity 1: same normalized brand -> several DCI
g = d.groupby("brand_norm")["dci_norm"].nunique()
amb = []
for b in g[g > 1].index:
    dci_list = "; ".join(sorted(d[d.brand_norm == b].dci_norm.unique()))
    amb.append({"type": "same_brand_several_dci", "a": b, "b": dci_list})
# ambiguity 2: brands at edit distance 1 with different DCI
brands = sorted(d["brand_norm"].unique())
m = cdist(brands, brands, scorer=Levenshtein.distance, dtype=np.uint8, score_cutoff=1, workers=-1)
bd = d.groupby("brand_norm")["dci_norm"].agg(lambda s: set(s)).to_dict()
for i, j in np.argwhere(np.triu(m == 1, k=1)):
    if bd[brands[i]] != bd[brands[j]]:
        amb.append({"type": "near_brand_diff_dci", "a": brands[i], "b": brands[j]})
amb_path = ROOT / "docs/ambiguity_nomenclature.csv"
pd.DataFrame(amb).to_csv(amb_path, index=False, encoding="utf-8-sig")
print(
    len(d),
    "rows;",
    d["brand_norm"].nunique(),
    "brands;",
    d["dci_norm"].nunique(),
    "DCI;",
    (d["in_scope_drug_n"] != "").sum(),
    "in-scope rows;",
    len(amb),
    "ambiguity cases",
)
