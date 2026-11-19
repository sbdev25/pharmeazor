import sys
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pharmeazor.normalize.dictionary import classify_dci, read_drug_list  # noqa: E402
from pharmeazor.normalize.text import normalize  # noqa: E402

SOURCES = {
    "ANPP": "pending (M2 investigation)",
    "ANSM Thésaurus": "pending (parser not merged)",
    "Pharm'Net": "not yet checked",
    "MEDAlgérie": "not yet checked (no registration)",
    "dzair-pharma": "not yet checked",
    "DailyMed/EMA": "not yet checked",
}
nom = pd.read_csv(ROOT / "configs/nomenclature.csv", dtype=str, keep_default_na=False)
nom["dci_norm"] = nom["dci"].map(normalize)
uniq = list(nom["dci_norm"].unique())
version, sha = nom["source_sheet"].iloc[0], nom["source_sha256"].iloc[0][:12]
dl, _, _ = read_drug_list(ROOT / "configs/drug_list.csv")
manual = pd.read_csv(ROOT / "configs/coverage_manual.csv", dtype=str, keep_default_na=False)
manual["k"] = manual["dci"].map(normalize)
override = {(r.k, r.source): r.value for r in manual.itertuples()}

rows = []
for _, r in dl.iterrows():
    d = normalize(r.iloc[2])
    ok = [u for u in uniq if classify_dci(d, u) in ("exact", "salt")]
    sub = nom[nom["dci_norm"].isin(ok)]
    if len(sub):
        nm = f"{len(sub)} rows / {sub['brand'].nunique()} brands"
    else:
        nm = "none found (to verify)"
    row = {"N°": r.iloc[0], "Classe": r.iloc[1], "DCI": r.iloc[2], f"Nomenclature ({version})": nm}
    for s, default in SOURCES.items():
        row[s] = override.get((d, s), default)
    rows.append(row)

df = pd.DataFrame(rows)
df.to_csv(ROOT / "docs/coverage.csv", index=False, encoding="utf-8-sig")
head = (
    f"# Coverage: drugs x sources\n\nGenerated {date.today()} by scripts/build_coverage.py. "
    f"Nomenclature: {version}, sha {sha}, {len(nom)} rows. "
    "Values: pending / not yet checked / not available / found.\n\n"
)
(ROOT / "docs/coverage.md").write_text(head + df.to_markdown(index=False), encoding="utf-8")
print(df.to_string())
