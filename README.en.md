# gross-error-check

[![tests](https://github.com/Hiago-Dantas/gross-error-check/actions/workflows/tests.yml/badge.svg)](https://github.com/Hiago-Dantas/gross-error-check/actions)

[🇧🇷 Português](README.md) · 🇺🇸 English

Checks a report (P&L, trial balance, BI dashboard…) against a trusted source **cell by cell**, using **gross error** instead of the difference of the totals.

> Study project based on a practice I use at work: when I checked a management P&L against accounting, looking only at line totals hid errors that cancelled out. Measuring the gross error per cell (line × branch × month) showed the real gap, which then went from 0.17% to under 0.1%.

## The problem

Comparing totals can fool you. If a freight invoice is booked in the wrong branch, branch A gets +18k and branch B gets −18k. The line total **matches**, so the report looks right.

| Measure | Formula | Cancels out? |
|---|---|---|
| Net difference | Σ (candidate − reference) | Yes: +18k and −18k give zero |
| **Gross error** | Σ \|candidate − reference\| per cell | **No**: gives 36k |

A "cell" is the combination of the key columns you choose, for example `line, branch, month`.

## What it shows

- Total **gross error** and **gross error rate** (gross error ÷ Σ\|reference\|).
- **Per group** (e.g. per P&L line): net difference, gross error and **how much of the error was hidden by cancellation**.
- **Worst cells**, with their share of the error and the running total (Pareto): usually a few cells explain almost all of it, so you start there.
- **Cells that exist on one side only** (wrong filter or join) count with their full value as error.
- Per-cell tolerance, absolute and/or relative, so rounding cents are not flagged.
- If a source is at a finer grain (e.g. per invoice), values are summed up to the cell grain before comparing.

## Example

The data in `examples/` is made up: a P&L with 5 lines × 8 branches × 3 months, and a "pipeline" version with 3 planted errors (freight in the wrong branch, payroll in the wrong month, one missing expense) and one cent of rounding.

```bash
pip install -e ".[dev]"
python examples/make_example.py
grosserror examples/reference.csv examples/candidate.csv \
  --keys line,branch,month --value amount --group-by line --report report.md
```

Part of the output ([full report](examples/report.md)):

| line | Net diff | Gross error | Hidden by cancellation | Cells out |
|---|---:|---:|---:|---:|
| 04 Payroll | 0.00 | 50,000.00 | 100.00% | 2 |
| 03 Freight | 0.00 | 36,000.00 | 100.00% | 2 |
| 05 Other expenses | 28,890.87 | 28,890.87 | 0.00% | 1 |

Payroll and freight have a **net difference of zero**. Looking only at totals, both lines would pass. The gross error shows 86k of hidden error in them.

The exit code is `0` on pass and `1` on fail, so it works as a *quality gate* in CI or in a Prefect/Airflow flow. With `--max-error-rate 0.001` the rule becomes the gross error rate (e.g. up to 0.1%).

## As a library

```python
import pandas as pd
from grosserror import compare
from grosserror.report import to_markdown

accounting = pd.read_csv("accounting.csv")
pipeline = pd.read_csv("pnl_pipeline.csv")

r = compare(accounting, pipeline, keys=["line", "branch", "month"], value="amount",
            group_by=["line"], abs_tolerance=0.01)
print(r.gross_error, r.gross_error_rate, r.cells_to_explain(0.8))
print(to_markdown(r))
r.cells.to_csv("cells.csv", index=False)  # every cell, to investigate
```

## Tests

```bash
pip install -e ".[dev]"
pytest
```

## Stack
Python · pandas · pytest · input as CSV or Parquet (or any DataFrame, from SQL Server, PostgreSQL, BigQuery…).

## License
MIT
