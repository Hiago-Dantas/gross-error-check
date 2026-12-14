"""Markdown report for a gross-error comparison."""

from __future__ import annotations

from .core import Result


def _n(x: float) -> str:
    return f"{x:,.2f}"


def _pct(x: float) -> str:
    return f"{x * 100:.2f}%"


def to_markdown(result: Result, top: int = 10) -> str:
    status = "✅ PASS" if result.ok else "❌ FAIL"
    lines = [
        "# Gross error report",
        f"**Status:** {status}",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Reference total | {_n(result.reference_total)} |",
        f"| Candidate total | {_n(result.candidate_total)} |",
        f"| Net difference | {_n(result.net_diff)} |",
        f"| **Gross error (Σ\\|diff\\| per cell)** | **{_n(result.gross_error)}** |",
        f"| Gross error rate | {_pct(result.gross_error_rate)} |",
        f"| Cells compared | {len(result.cells):,} |",
        f"| Cells out of tolerance | {result.cells_out_of_tolerance:,} |",
        f"| Cells that explain 80% of the error | {result.cells_to_explain(0.8):,} |",
    ]

    if result.groups:
        header = " | ".join(result.group_by)
        lines += [
            "",
            "## By group (worst first)",
            "",
            f"| {header} | Net diff | Gross error | Hidden by cancellation | Cells out |",
            "|" + "---|" * len(result.group_by) + "---:|---:|---:|---:|",
        ]
        for g in result.groups:
            name = " | ".join(str(v) for v in g.group)
            lines.append(
                f"| {name} | {_n(g.net_diff)} | {_n(g.gross_error)} | "
                f"{_pct(g.cancellation)} | {g.cells_out_of_tolerance} |"
            )

    if result.gross_error:
        cols = result.keys
        lines += [
            "",
            f"## Top {top} cells",
            "",
            "| " + " | ".join(cols) + " | Reference | Candidate | Diff | Share | Cumulative | Presence |",
            "|" + "---|" * len(cols) + "---:|---:|---:|---:|---:|---|",
        ]
        for _, row in result.top_cells(top).iterrows():
            keys = " | ".join(str(row[c]) for c in cols)
            lines.append(
                f"| {keys} | {_n(row['reference'])} | {_n(row['candidate'])} | "
                f"{_n(row['diff'])} | {_pct(row['share'])} | {_pct(row['cum_share'])} | {row['presence']} |"
            )
    return "\n".join(lines) + "\n"
