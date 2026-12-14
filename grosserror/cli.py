"""Command line: grosserror reference.csv candidate.csv --keys ... --value ..."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from .core import compare
from .report import to_markdown


def _read(path: str) -> pd.DataFrame:
    p = Path(path)
    if p.suffix.lower() == ".parquet":
        return pd.read_parquet(p)
    return pd.read_csv(p, dtype=str, sep=None, engine="python")


def _split(text: str | None) -> list[str]:
    return [c.strip() for c in (text or "").split(",") if c.strip()]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="grosserror",
        description="Compare two versions of a report cell by cell using gross error (sum of |diff|).",
    )
    ap.add_argument("reference", help="CSV/Parquet with the trusted numbers (e.g. accounting)")
    ap.add_argument("candidate", help="CSV/Parquet with the numbers to validate (e.g. your pipeline)")
    ap.add_argument("--keys", required=True, help="comma-separated columns that define a cell")
    ap.add_argument("--value", required=True, help="numeric column to compare")
    ap.add_argument("--group-by", help="comma-separated subset of keys for the per-group table")
    ap.add_argument("--abs-tolerance", type=float, default=0.01)
    ap.add_argument("--rel-tolerance", type=float, default=0.0)
    ap.add_argument("--max-error-rate", type=float, default=None,
                    help="pass if gross error / Σ|reference| is at most this (e.g. 0.001)")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--report", help="write the markdown report to this file")
    ap.add_argument("--cells-csv", help="write every compared cell to this CSV")
    args = ap.parse_args(argv)

    result = compare(
        _read(args.reference),
        _read(args.candidate),
        keys=_split(args.keys),
        value=args.value,
        group_by=_split(args.group_by),
        abs_tolerance=args.abs_tolerance,
        rel_tolerance=args.rel_tolerance,
    )
    text = to_markdown(result, top=args.top)
    if args.report:
        Path(args.report).write_text(text, encoding="utf-8")
    print(text)
    if args.cells_csv:
        result.cells.to_csv(args.cells_csv, index=False)

    if args.max_error_rate is not None:
        return 0 if result.gross_error_rate <= args.max_error_rate else 1
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(main())
