"""Helpers shared by the drug_list / coverage / dictionary scripts."""

import csv
import io
import re
from pathlib import Path

import pandas as pd


def read_drug_list(path):
    raw = Path(path).read_bytes()
    enc = "utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"
    text = raw.decode(enc)
    sep = csv.Sniffer().sniff(text.splitlines()[0], delimiters=",;\t").delimiter
    df = pd.read_csv(io.StringIO(text), sep=sep, dtype=str, keep_default_na=False)
    return df, sep, enc


def _tokens(s: str) -> set[str]:
    return {t for t in re.split(r"[ +/]", s) if t}


def classify_dci(drug_norm: str, dci_norm: str) -> str | None:
    """exact | salt (extra words, no '+') | combo ('+' or '/') | None."""
    if not drug_norm:
        return None
    if dci_norm == drug_norm:
        return "exact"
    if not _tokens(drug_norm) <= _tokens(dci_norm):
        return None
    return "combo" if ("+" in dci_norm or "/" in dci_norm) else "salt"
