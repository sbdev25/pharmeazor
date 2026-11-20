"""Build a DRAFT of eval/name_variants.csv from configs/nomenclature.csv and configs/drug_list.csv.

Every expected value (DCI, brand, row keys) is read from the nomenclature file and copied exactly
as written there. Typos, case changes, ambiguous beginnings and not_found names are synthetic and
labelled as such (column origin). The draft is reviewed by hand before it becomes the final file.

Run from the repository root:  python scripts/make_name_variants.py
"""

from __future__ import annotations

import math
import random
import re
import unicodedata
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz

NOMENCLATURE = Path("configs/nomenclature.csv")
DRUG_LIST = Path("configs/drug_list.csv")
OUT = Path("eval/name_variants.csv")
SEED = 20261117

# Pilot drugs (proposed by M5, M1 confirming), written as in drug_list.csv without accents.
PILOT_DCI = [
    "paracetamol",
    "ibuprofene",
    "acide acetylsalicylique",
    "clarithromycine",
    "metronidazole",
    "amoxicilline",
    "ramipril",
    "valsartan",
    "bisoprolol",
    "amlodipine",
]
PILOT_SHARE = 0.6  # wanted share of rows on pilot drugs (asked by M5)
MAX_ROWS_PER_OTHER_DRUG = 3  # brand, DCI string, one typo
MAX_AMBIGUOUS = 6
MAX_SIMILAR_PAIRS = 3
AMBIGUOUS_RATIO = 88  # near-identical names: their shared beginning is ambiguous
SIMILAR_RATIO = 80  # similar names with no DCI string in common
MIN_TYPO_LETTERS = 5  # no typos on shorter names (they collide with other names)
# Invented strings, not taken from memory. The script rejects any that is close to a real name.
NOT_FOUND_NAMES = ["ZORVELIX", "QUENTRABAN 50", "MELVOTAR PLUS", "XIDRAMOLINE"]
NOT_FOUND_MAX_RATIO = 75

TYPO_TYPES = ["typo_missing", "typo_swap", "typo_double", "typo_accent"]
NATURAL_TYPES = {"brand_exact", "dci_exact"}
ACCENTS = {"a": "àâ", "e": "éèêë", "i": "îï", "o": "ôö", "u": "ùûü"}
COLUMNS = [
    "variant_text",
    "variant_type",
    "expected_dci",
    "expected_brand",
    "source_sheet_rows",
    "row_numbers",
    "is_ambiguous",
    "drug_list_n",
    "in_pilot",
    "origin",
    "notes",
]


def norm(text: str) -> str:
    """Lowercase, strip accents, keep only letters and digits separated by single spaces."""
    text = unicodedata.normalize("NFKD", str(text))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def letter_count(text: str) -> int:
    return sum(1 for c in text if c.isalpha())


def shared_tokens(a: str, b: str) -> str:
    """Leading whole words that two normalized names have in common."""
    common = []
    for x, y in zip(a.split(), b.split(), strict=False):
        if x != y:
            break
        common.append(x)
    return " ".join(common)


def _typo_once(text: str, kind: str, rng: random.Random) -> str | None:
    letters = [i for i, c in enumerate(text) if c.isalpha()]
    if kind == "typo_accent":
        letters = [i for i in letters if text[i].lower() in ACCENTS]
    if not letters:
        return None
    i = rng.choice(letters)
    if kind == "typo_missing":
        return text[:i] + text[i + 1 :]
    if kind == "typo_double":
        return text[:i] + text[i] + text[i:]
    if kind == "typo_accent":
        new = rng.choice(ACCENTS[text[i].lower()])
        return text[:i] + (new.upper() if text[i].isupper() else new) + text[i + 1 :]
    if i + 1 < len(text) and text[i + 1].isalpha() and text[i] != text[i + 1]:
        return text[:i] + text[i + 1] + text[i] + text[i + 2 :]
    return None


def make_typo(text: str, kind: str, rng: random.Random, taken: set[str]) -> tuple[str, str] | None:
    """One synthetic typo of the wanted kind (others are tried if it is impossible).

    Missing, swapped and doubled letters must not give a real name. An accent typo keeps the
    normalized spelling on purpose: the normalizer should still find the name.
    """
    if letter_count(text) < MIN_TYPO_LETTERS:
        return None
    start = TYPO_TYPES.index(kind)
    for step in range(len(TYPO_TYPES)):
        current = TYPO_TYPES[(start + step) % len(TYPO_TYPES)]
        for _ in range(30):
            new = _typo_once(text, current, rng)
            if new is None or new == text or not norm(new):
                continue
            if current == "typo_accent" or norm(new) not in taken:
                return new, current
    return None


def keys(rows: pd.DataFrame, column: str) -> str:
    return ";".join(rows[column])


def build_variants(
    df: pd.DataFrame, drugs: list[tuple[str, str]], seed: int = SEED
) -> pd.DataFrame:
    """drugs: (N, DCI text) pairs read from drug_list.csv."""
    rng = random.Random(seed)
    df = df.copy()
    df["dci_n"] = df["dci"].map(norm)
    df["brand_n"] = df["brand"].map(norm)
    taken = set(df["dci_n"]) | set(df["brand_n"])
    out: list[dict] = []
    seen: set[tuple[str, str]] = set()
    drug_of_row: dict[str, str] = {}
    pilot_ns: set[str] = set()

    def drugs_of(rows: pd.DataFrame) -> tuple[str, int]:
        ns = sorted({drug_of_row[r] for r in rows["source_sheet_row"] if r in drug_of_row}, key=int)
        return ";".join(ns), int(any(n in pilot_ns for n in ns))

    def add(text, vtype, dci, brand, rows, notes, ambiguous=0, origin=None, drug_n=None):
        if (text, vtype) in seen:
            return
        seen.add((text, vtype))
        found_n, pilot = drugs_of(rows)
        out.append(
            {
                "variant_text": text,
                "variant_type": vtype,
                "expected_dci": dci,
                "expected_brand": brand,
                "source_sheet_rows": keys(rows, "source_sheet_row"),
                "row_numbers": keys(rows, "row_number"),
                "is_ambiguous": ambiguous,
                "drug_list_n": found_n if drug_n is None else drug_n,
                "in_pilot": pilot,
                "origin": origin or ("natural" if vtype in NATURAL_TYPES else "synthetic"),
                "notes": notes,
            }
        )

    # 1. Match each drug of the list to its single-substance rows in the nomenclature.
    matched = []
    for n, text in drugs:
        if re.search(r"[/+]", text):
            print(f"WARNING: drug {n} '{text}' is a combination in the list: skipped")
            continue
        pattern = norm(re.split(r"[(,]", text)[0])
        mask = df["dci_n"].str.contains(rf"\b{re.escape(pattern)}\b", regex=True)
        single = df[mask & ~df["dci"].str.contains(r"[/+]", regex=True)]
        if not pattern or single.empty:
            print(f"WARNING: no single-substance row in the nomenclature for drug {n} '{text}'")
            continue
        n_text = norm(text)
        is_pilot = any(n_text == p or n_text.startswith(p + " ") for p in PILOT_DCI)
        matched.append((n, text, single, is_pilot))
        for row in single["source_sheet_row"]:
            drug_of_row[row] = n
        if is_pilot:
            pilot_ns.add(n)
    found_pilot = {n for n, _, _, p in matched if p}
    for p in PILOT_DCI:
        if not any(
            norm(t) == p or norm(t).startswith(p + " ") for n, t in drugs if n in found_pilot
        ):
            print(f"WARNING: pilot drug '{p}' not matched in drug_list.csv / nomenclature.csv")

    def pick_brand(single: pd.DataFrame, plain_dci: str) -> str:
        """First brand (alphabetical) of the plain DCI, preferring one with a single DCI string."""
        brands = sorted(single.loc[single["dci"] == plain_dci, "brand"].unique(), key=norm)

        def rank(brand: str) -> tuple[bool, bool]:
            several_dci = df.loc[df["brand"] == brand, "dci"].nunique() > 1
            return several_dci, letter_count(brand) < MIN_TYPO_LETTERS

        return sorted(brands, key=rank)[0]

    # 2. Pilot drugs: five to six rows each. Other drugs are added at the end, within a row budget.
    pilot = [m for m in matched if m[3]]
    others = [m for m in matched if not m[3]]

    for k, (n, text, single, _) in enumerate(pilot):
        plain_dci = min(single["dci"].unique(), key=len)
        long_dci = max(single["dci"].unique(), key=len)
        brand = pick_brand(single, plain_dci)
        brand_rows = df[df["brand"] == brand]
        brand_dci = ";".join(dict.fromkeys(brand_rows["dci"]))
        dci_rows = df[df["dci"] == plain_dci]
        add(brand, "brand_exact", brand_dci, brand, brand_rows, f"pilot drug {n}")
        add(plain_dci, "dci_exact", plain_dci, "", dci_rows, f"pilot drug {n}")
        if long_dci != plain_dci:
            add(
                long_dci, "dci_exact", long_dci, "", df[df["dci"] == long_dci], "longest DCI string"
            )
        if norm(text) == norm(plain_dci) and text != plain_dci:
            add(
                text,
                "case_accent",
                plain_dci,
                "",
                dci_rows,
                "spelling taken from drug_list.csv",
                origin="natural",
            )
        else:
            plain_brand = "".join(
                c for c in unicodedata.normalize("NFKD", brand) if not unicodedata.combining(c)
            )
            add(
                plain_brand.lower(),
                "case_accent",
                brand_dci,
                brand,
                brand_rows,
                "lowercase, accents removed",
            )
        typo = make_typo(brand, TYPO_TYPES[k % 4], rng, taken)
        if typo:
            add(
                typo[0],
                typo[1],
                brand_dci,
                brand,
                brand_rows,
                f"synthetic typo of the brand {brand}",
            )
        typo = make_typo(plain_dci, TYPO_TYPES[(k + 2) % 4], rng, taken)
        if typo:
            add(typo[0], typo[1], plain_dci, "", dci_rows, "synthetic typo of the DCI string")

    # 3. Pairs of similar names, found by distance between the names in the nomenclature.
    names = sorted(df["brand_n"].unique())
    dcis_of = df.groupby("brand_n")["dci_n"].agg(set)
    near, cross = [], []
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            ratio = fuzz.ratio(a, b)
            if ratio >= AMBIGUOUS_RATIO:
                near.append((ratio, a, b))
            if ratio >= SIMILAR_RATIO and not (dcis_of[a] & dcis_of[b]):
                cross.append((ratio, a, b))

    def on_list(name: str) -> int:
        return int(bool(drugs_of(df[df["brand_n"] == name])[0]))

    cross.sort(key=lambda p: (-(on_list(p[1]) + on_list(p[2])), -p[0]))
    for ratio, a, b in cross[:MAX_SIMILAR_PAIRS]:
        for name, partner in ((a, b), (b, a)):
            rows = df[df["brand_n"] == name]
            brand = rows["brand"].iloc[0]
            add(
                brand,
                "brand_exact",
                ";".join(dict.fromkeys(rows["dci"])),
                brand,
                rows,
                f"similar to '{partner}' (ratio {ratio:.1f}) but another DCI string",
            )

    candidates = {}
    for ratio, a, b in sorted(near, reverse=True):
        prefix = shared_tokens(a, b)
        if len(prefix) < MIN_TYPO_LETTERS or prefix in taken or prefix in candidates:
            continue
        rows = df[(df["brand_n"] == prefix) | df["brand_n"].str.startswith(prefix + " ")]
        candidates[prefix] = (ratio, rows)
    ranked = sorted(
        candidates.items(), key=lambda kv: (-(kv[1][1]["dci"].nunique() > 1), -kv[1][0])
    )
    for prefix, (ratio, rows) in ranked[:MAX_AMBIGUOUS]:
        add(
            prefix.upper(),
            "ambiguous",
            "",
            "",
            rows,
            f"shared beginning of near-identical brands (ratio {ratio:.1f}); "
            f"brands: {rows['brand'].nunique()}, DCI strings: {rows['dci'].nunique()}; "
            "must be flagged, not guessed",
            ambiguous=1,
        )

    # 4. Names that are not in the nomenclature: the normalizer must return nothing.
    empty = df.iloc[0:0]
    for name in NOT_FOUND_NAMES:
        closest = max(fuzz.ratio(norm(name), t) for t in taken)
        if norm(name) in taken or closest >= NOT_FOUND_MAX_RATIO:
            print(f"WARNING: not_found name '{name}' is too close to a real name: skipped")
            continue
        add(
            name,
            "not_found",
            "",
            "",
            empty,
            f"invented name, closest real name ratio {closest:.1f}",
            drug_n="",
        )

    # 5. Other drugs, within the row budget that keeps the pilot share close to PILOT_SHARE.
    pilot_rows = sum(row["in_pilot"] for row in out)
    needed = math.ceil(pilot_rows * (1 - PILOT_SHARE) / PILOT_SHARE) - (len(out) - pilot_rows)
    if others and needed > 0:
        per_drug = min(MAX_ROWS_PER_OTHER_DRUG, max(1, needed // len(others)))
        used = min(len(others), math.ceil(needed / per_drug))
        for j, (n, _, single, _) in enumerate(others[i * len(others) // used] for i in range(used)):
            plain_dci = min(single["dci"].unique(), key=len)
            brand = pick_brand(single, plain_dci)
            brand_rows = df[df["brand"] == brand]
            brand_dci = ";".join(dict.fromkeys(brand_rows["dci"]))
            dci_rows = df[df["dci"] == plain_dci]
            if per_drug == 1 and j % 2 == 1:
                add(plain_dci, "dci_exact", plain_dci, "", dci_rows, f"drug {n}")
                continue
            add(brand, "brand_exact", brand_dci, brand, brand_rows, f"drug {n}")
            if per_drug >= 2:
                add(plain_dci, "dci_exact", plain_dci, "", dci_rows, f"drug {n}")
            if per_drug >= 3:
                typo = make_typo(brand, TYPO_TYPES[j % 4], rng, taken)
                if typo:
                    add(
                        typo[0], typo[1], brand_dci, brand, brand_rows, f"synthetic typo of {brand}"
                    )

    return pd.DataFrame(out, columns=COLUMNS)


def read_drugs(path: Path) -> list[tuple[str, str]]:
    table = pd.read_csv(path, dtype=str, encoding="utf-8-sig").fillna("")
    dci_column = next(c for c in table.columns if c.startswith("DCI"))
    return list(zip(table[table.columns[0]], table[dci_column], strict=True))


def main() -> None:
    df = pd.read_csv(NOMENCLATURE, dtype=str).fillna("")
    drugs = read_drugs(DRUG_LIST)
    print(f"{len(drugs)} drugs read from {DRUG_LIST}")
    result = build_variants(df, drugs)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUT, index=False)
    print(f"{len(result)} rows written to {OUT}")
    print(result["variant_type"].value_counts().to_string())
    on_pilot = int(result["in_pilot"].sum())
    print(f"rows on pilot drugs: {on_pilot} of {len(result)} ({100 * on_pilot / len(result):.0f}%)")


if __name__ == "__main__":
    main()
