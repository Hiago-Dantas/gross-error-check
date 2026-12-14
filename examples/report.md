# Gross error report
**Status:** ❌ FAIL

| Metric | Value |
|---|---:|
| Reference total | 1,530,865.25 |
| Candidate total | 1,559,756.12 |
| Net difference | 28,890.87 |
| **Gross error (Σ\|diff\| per cell)** | **114,890.87** |
| Gross error rate | 0.30% |
| Cells compared | 120 |
| Cells out of tolerance | 5 |
| Cells that explain 80% of the error | 4 |

## By group (worst first)

| line | Net diff | Gross error | Hidden by cancellation | Cells out |
|---|---:|---:|---:|---:|
| 04 Payroll | 0.00 | 50,000.00 | 100.00% | 2 |
| 03 Freight | 0.00 | 36,000.00 | 100.00% | 2 |
| 05 Other expenses | 28,890.87 | 28,890.87 | 0.00% | 1 |
| 01 Revenue | 0.00 | 0.00 | 0.00% | 0 |
| 02 Cost of goods | 0.00 | 0.00 | 0.00% | 0 |

## Top 6 cells

| line | branch | month | Reference | Candidate | Diff | Share | Cumulative | Presence |
|---|---|---|---:|---:|---:|---:|---:|---|
| 05 Other expenses | B08 | 2026-03 | -28,890.86 | 0.00 | 28,890.86 | 25.15% | 25.15% | reference_only |
| 04 Payroll | B01 | 2026-03 | -89,948.07 | -64,948.07 | 25,000.00 | 21.76% | 46.91% | both |
| 04 Payroll | B01 | 2026-02 | -68,139.38 | -93,139.38 | -25,000.00 | 21.76% | 68.67% | both |
| 03 Freight | B03 | 2026-02 | -38,055.67 | -56,055.67 | -18,000.00 | 15.67% | 84.33% | both |
| 03 Freight | B06 | 2026-02 | -44,599.85 | -26,599.85 | 18,000.00 | 15.67% | 100.00% | both |
| 05 Other expenses | B04 | 2026-01 | -44,510.78 | -44,510.77 | 0.01 | 0.00% | 100.00% | both |
