import pandas as pd

df = pd.read_csv("configs/nomenclature.csv", dtype=str, keep_default_na=False)
print(df.shape)
print(list(df.columns))
print("distinct DCI:", df["dci"].nunique(), "| distinct brands:", df["brand"].nunique())
print("duplicate source_sheet_row:", df["source_sheet_row"].duplicated().sum())
print("duplicate registration_number:", df["registration_number"].duplicated().sum())
print("source_sheet:", df["source_sheet"].unique(), "| sha:", df["source_sha256"].unique())
for c in ["list_class", "p1", "p2", "type", "status", "holder_country"]:
    print("\n", c)
    print(df[c].value_counts().head(12))
print("\nempty cells per column:")
print((df == "").sum())
