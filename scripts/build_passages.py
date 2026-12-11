"""Write all passages of the ingested documents to a JSONL file (derived data)."""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

from pharmeazor.retrieve.passages import (
    anpp_passages,
    ansm_passages,
    dailymed_passages,
    ministry_passages,
    pharmnet_passages,
)


def build(db_path: str, out_path: str) -> int:
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT doc_id, drug_name, source_name, authority_level, source_url, "
        "collected_at, text_path FROM documents ORDER BY source_name, drug_name, doc_id"
    ).fetchall()
    count = 0
    with Path(out_path).open("w", encoding="utf-8", newline="\n") as out:
        for r in rows:
            text = Path(r["text_path"]).read_text(encoding="utf-8")
            if r["source_name"] == "anpp":
                passages, _ = anpp_passages(text, r["doc_id"])
            elif r["source_name"] == "ministry":
                passages = ministry_passages(text, r["doc_id"])
            elif r["source_name"] == "ansm":
                passages = ansm_passages(text, r["doc_id"])
            elif r["source_name"] == "pharmnet":
                passages = pharmnet_passages(text, r["doc_id"])
            elif r["source_name"] == "dailymed":
                passages = dailymed_passages(text, r["doc_id"])
            else:
                continue  # other sources: not cut yet
            for p in passages:
                record = p.model_dump()
                record.update(
                    drug_name=r["drug_name"],
                    source_name=r["source_name"],
                    authority_level=r["authority_level"],
                    source_url=r["source_url"],
                    collected_at=r["collected_at"],
                )
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
                count += 1
    return count


if __name__ == "__main__":
    db = sys.argv[1] if len(sys.argv) > 1 else "data/db/pharmeazor.sqlite"
    dest = sys.argv[2] if len(sys.argv) > 2 else "data/cache/passages.jsonl"
    print("passages written:", build(db, dest))
