# src/pharmeazor/convert/ansm_cli.py
"""Command line: read the hand-saved ANSM PDF and write interactions_ansm.csv.

    python -m pharmeazor.convert.ansm_cli --pdf PATH --out PATH
        --source-url URL --downloaded-at YYYY-MM-DD

The PDF and the CSV carry ANSM text and stay OUT of Git. For safety the CLI
refuses to write the CSV inside a git working tree (use --allow-in-repo only
if you know the path is git-ignored). It also refuses to overwrite the PDF,
and it does not create the output folder: a missing folder is an error.
The CSV is written as UTF-8 without a byte order mark.
"""

import argparse
import logging
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from pharmeazor.convert.ansm import (
    DEFAULT_VERSION,
    AnsmError,
    parse_ansm_pdf,
    rows_to_csv_text,
)

logger = logging.getLogger(__name__)


def _inside_git_tree(path: Path) -> bool:
    """True if any parent folder of ``path`` contains a .git entry."""
    return any((parent / ".git").exists() for parent in path.resolve().parents)


def _same_file(first: Path, second: Path) -> bool:
    """True if both paths point to the same file (aliases like sub/.. included)."""
    try:
        return first.samefile(second)
    except OSError:  # one of the two does not exist (yet)
        return first.resolve() == second.resolve()


def _iso_date(value: str) -> str:
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"not a YYYY-MM-DD date: {value!r}") from exc
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="ANSM Thesaurus PDF to CSV")
    parser.add_argument("--pdf", type=Path, required=True, help="hand-saved PDF")
    parser.add_argument("--out", type=Path, required=True, help="CSV to write")
    parser.add_argument("--source-url", required=True, help="URL the PDF came from")
    parser.add_argument(
        "--downloaded-at", type=_iso_date, required=True, help="download date, YYYY-MM-DD"
    )
    parser.add_argument("--version", default=DEFAULT_VERSION, help="source version string")
    parser.add_argument("--version-note", default="", help="free note stored on every row")
    parser.add_argument("--allow-in-repo", action="store_true", help="allow --out in a git tree")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if _same_file(args.out, args.pdf):
        print(f"refused: --out and --pdf are the same file: {args.out}", file=sys.stderr)
        return 2
    if not args.allow_in_repo and _inside_git_tree(args.out):
        print(f"refused: {args.out} is inside a git working tree", file=sys.stderr)
        return 2
    if args.out.is_dir():
        print(f"error: --out is a folder, give a file path: {args.out}", file=sys.stderr)
        return 2
    if not args.out.parent.is_dir():
        print(f"error: output folder does not exist: {args.out.parent}", file=sys.stderr)
        return 2
    try:
        rows, report = parse_ansm_pdf(
            args.pdf,
            args.version,
            args.version_note,
            source_url=args.source_url,
            downloaded_at=args.downloaded_at,
        )
    except (AnsmError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    # UTF-8 without BOM. Readers that use utf-8-sig still read this file.
    args.out.write_text(rows_to_csv_text(rows), encoding="utf-8", newline="")
    print("\n".join(report.summary_lines()))
    print(f"wrote {len(rows)} rows to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
