"""Gross-error validation: compare two versions of the same report cell by cell.

A report "cell" is one combination of the key columns (for example
line x branch x month). Comparing only totals hides errors that cancel out:
+100 in one cell and -100 in another give a net difference of zero.
The gross error, the sum of absolute differences per cell, does not cancel.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


@dataclass
class GroupSummary:
    """Net vs gross difference for one group (for example one report line)."""

    group: tuple
    reference_total: float
    candidate_total: float
    net_diff: float
    gross_error: float
    cells: int
    cells_out_of_tolerance: int

    @property
    def cancellation(self) -> float:
        """Share of the gross error hidden by cancellation (0 = none, 1 = all)."""
        if self.gross_error == 0:
            return 0.0
        return 1 - abs(self.net_diff) / self.gross_error


@dataclass
class Result:
    keys: list[str]
    value: str
    group_by: list[str]
    cells: pd.DataFrame
    groups: list[GroupSummary] = field(default_factory=list)
    reference_total: float = 0.0
    candidate_total: float = 0.0
    net_diff: float = 0.0
    gross_error: float = 0.0
    gross_reference: float = 0.0

    @property
    def gross_error_rate(self) -> float:
        """Gross error divided by the sum of absolute reference values."""
        if self.gross_reference == 0:
            return 0.0 if self.gross_error == 0 else float("inf")
        return self.gross_error / self.gross_reference

    @property
    def cells_out_of_tolerance(self) -> int:
        return int((~self.cells["ok"]).sum())

    @property
    def ok(self) -> bool:
        return self.cells_out_of_tolerance == 0

    def top_cells(self, n: int = 10) -> pd.DataFrame:
        """The n cells with the largest absolute difference, with their share of the gross error."""
        top = self.cells[self.cells["abs_diff"] > 0]
        top = top.sort_values("abs_diff", ascending=False).head(n).copy()
        top["share"] = top["abs_diff"] / self.gross_error if self.gross_error else 0.0
        top["cum_share"] = top["share"].cumsum()
        return top

    def cells_to_explain(self, share: float = 0.8) -> int:
        """How many of the worst cells explain `share` of the gross error (Pareto)."""
        if self.gross_error == 0:
            return 0
        ordered = self.cells["abs_diff"].sort_values(ascending=False)
        cum = ordered.cumsum() / self.gross_error
        return int((cum < share).sum()) + 1


def compare(
    reference: pd.DataFrame,
    candidate: pd.DataFrame,
    keys: list[str],
    value: str,
    group_by: list[str] | None = None,
    abs_tolerance: float = 0.01,
    rel_tolerance: float = 0.0,
) -> Result:
    """Compare `value` between two dataframes at the grain given by `keys`.

    Rows with the same keys are summed first, so both sides can be at a finer
    grain than the report. A cell missing on one side counts as zero there,
    so the whole value becomes error. A cell is within tolerance when
    |diff| <= max(abs_tolerance, rel_tolerance * |reference|).
    """
    if not keys:
        raise ValueError("at least one key column is required")
    group_by = list(group_by or [])
    missing = [c for c in group_by if c not in keys]
    if missing:
        raise ValueError(f"group_by columns must be part of keys: {missing}")
    for name, df in (("reference", reference), ("candidate", candidate)):
        absent = [c for c in [*keys, value] if c not in df.columns]
        if absent:
            raise ValueError(f"{name} is missing columns: {absent}")

    def prepare(df: pd.DataFrame) -> pd.DataFrame:
        out = df[[*keys, value]].copy()
        out[value] = pd.to_numeric(out[value], errors="coerce").fillna(0.0)
        for k in keys:
            out[k] = out[k].astype("string").str.strip().fillna("")
        return out.groupby(keys, as_index=False, dropna=False)[value].sum()

    ref = prepare(reference).rename(columns={value: "reference"})
    cand = prepare(candidate).rename(columns={value: "candidate"})
    cells = ref.merge(cand, on=keys, how="outer", indicator=True)
    cells["presence"] = cells["_merge"].map(
        {"both": "both", "left_only": "reference_only", "right_only": "candidate_only"}
    ).astype(str)
    cells = cells.drop(columns="_merge")
    cells[["reference", "candidate"]] = cells[["reference", "candidate"]].fillna(0.0)
    cells["diff"] = cells["candidate"] - cells["reference"]
    cells["abs_diff"] = cells["diff"].abs()
    limit = (cells["reference"].abs() * rel_tolerance).clip(lower=abs_tolerance)
    cells["ok"] = cells["abs_diff"] <= limit + 1e-9  # float noise
    cells = cells.sort_values(keys).reset_index(drop=True)

    result = Result(
        keys=list(keys),
        value=value,
        group_by=group_by,
        cells=cells,
        reference_total=float(cells["reference"].sum()),
        candidate_total=float(cells["candidate"].sum()),
        net_diff=float(cells["diff"].sum()),
        gross_error=float(cells["abs_diff"].sum()),
        gross_reference=float(cells["reference"].abs().sum()),
    )

    if group_by:
        for group, part in cells.groupby(group_by, sort=True):
            group = group if isinstance(group, tuple) else (group,)
            result.groups.append(
                GroupSummary(
                    group=group,
                    reference_total=float(part["reference"].sum()),
                    candidate_total=float(part["candidate"].sum()),
                    net_diff=float(part["diff"].sum()),
                    gross_error=float(part["abs_diff"].sum()),
                    cells=len(part),
                    cells_out_of_tolerance=int((~part["ok"]).sum()),
                )
            )
        result.groups.sort(key=lambda g: g.gross_error, reverse=True)
    return result
