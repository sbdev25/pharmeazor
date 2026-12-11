"""Append one row to AI_USAGE.md (CRLF-safe).

Usage: python scripts/add_ai_usage_row.py DATE MEMBER TOOL "PURPOSE" "WHAT I CHANGED"
"""

import sys
from pathlib import Path


def main() -> None:
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    date, member, tool, purpose, changed = sys.argv[1:]
    row = f"| {date} | {member} | {tool} | {purpose} | {changed} |"
    if not row.isascii():
        sys.exit("row must be ASCII only")
    p = Path("AI_USAGE.md")
    data = p.read_bytes()
    if not data.endswith(b"\r\n"):
        sys.exit("AI_USAGE.md does not end with CRLF")
    if row.encode("ascii") in data:
        sys.exit("row already present")
    p.write_bytes(data + row.encode("ascii") + b"\r\n")
    new = p.read_bytes()
    rows = sum(1 for ln in new.split(b"\n") if ln.startswith(b"| 2026-"))
    print("rows:", rows, "| crlf:", new.count(b"\r\n"), "lf:", new.count(b"\n"))


if __name__ == "__main__":
    main()
