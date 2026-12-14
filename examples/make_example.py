"""Build a fictional P&L (line x branch x month) and a "pipeline" version with planted errors.

All numbers are made up. Run: python examples/make_example.py
"""

from __future__ import annotations

import csv
import random
from pathlib import Path

HERE = Path(__file__).parent
LINES = ["01 Revenue", "02 Cost of goods", "03 Freight", "04 Payroll", "05 Other expenses"]
BRANCHES = [f"B{n:02d}" for n in range(1, 9)]
MONTHS = ["2026-01", "2026-02", "2026-03"]
BASE = {"01 Revenue": 900_000, "02 Cost of goods": -620_000, "03 Freight": -35_000,
        "04 Payroll": -80_000, "05 Other expenses": -40_000}


def main() -> None:
    rnd = random.Random(42)
    reference = []
    for line in LINES:
        for b in BRANCHES:
            for m in MONTHS:
                value = round(BASE[line] * rnd.uniform(0.6, 1.4), 2)
                reference.append({"line": line, "branch": b, "month": m, "amount": value})

    candidate = [dict(r) for r in reference]

    def cell(line, branch, month):
        return next(r for r in candidate if (r["line"], r["branch"], r["month"]) == (line, branch, month))

    # 1) Freight invoice booked in the wrong branch: +18k in B03, -18k in B06 -> net zero for the line.
    cell("03 Freight", "B03", "2026-02")["amount"] -= 18_000
    cell("03 Freight", "B06", "2026-02")["amount"] += 18_000
    # 2) Payroll accrual in the wrong month: moves 25k from March to February in B01.
    cell("04 Payroll", "B01", "2026-02")["amount"] -= 25_000
    cell("04 Payroll", "B01", "2026-03")["amount"] += 25_000
    # 3) A small expense of one branch missing in March (filter bug).
    candidate.remove(cell("05 Other expenses", "B08", "2026-03"))
    # 4) Rounding noise that should stay within tolerance.
    cell("05 Other expenses", "B04", "2026-01")["amount"] += 0.01

    for name, rows in (("reference.csv", reference), ("candidate.csv", candidate)):
        with open(HERE / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["line", "branch", "month", "amount"])
            w.writeheader()
            for r in rows:
                w.writerow({**r, "amount": f"{r['amount']:.2f}"})
    print(f"wrote {len(reference)} reference rows and {len(candidate)} candidate rows")


if __name__ == "__main__":
    main()
