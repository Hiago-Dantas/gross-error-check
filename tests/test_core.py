import pandas as pd
import pytest

from grosserror import compare
from grosserror.cli import main
from grosserror.report import to_markdown


def df(rows):
    return pd.DataFrame(rows, columns=["line", "branch", "amount"])


REF = df([
    ("Revenue", "B1", 100.0),
    ("Revenue", "B2", 200.0),
    ("Freight", "B1", -50.0),
    ("Freight", "B2", -30.0),
])


def test_identical_reports_pass():
    r = compare(REF, REF.copy(), keys=["line", "branch"], value="amount")
    assert r.ok
    assert r.gross_error == 0
    assert r.net_diff == 0
    assert r.cells_to_explain() == 0


def test_cancelling_errors_show_in_gross_but_not_net():
    cand = REF.copy()
    cand.loc[2, "amount"] = -60.0  # Freight B1 -10
    cand.loc[3, "amount"] = -20.0  # Freight B2 +10
    r = compare(REF, cand, keys=["line", "branch"], value="amount", group_by=["line"])
    assert r.net_diff == pytest.approx(0)
    assert r.gross_error == pytest.approx(20)
    assert not r.ok
    freight = next(g for g in r.groups if g.group == ("Freight",))
    assert freight.net_diff == pytest.approx(0)
    assert freight.gross_error == pytest.approx(20)
    assert freight.cancellation == pytest.approx(1.0)


def test_missing_cell_counts_as_full_error():
    cand = REF.drop(index=1)
    r = compare(REF, cand, keys=["line", "branch"], value="amount")
    row = r.cells[(r.cells["line"] == "Revenue") & (r.cells["branch"] == "B2")].iloc[0]
    assert row["presence"] == "reference_only"
    assert r.gross_error == pytest.approx(200)


def test_finer_grain_is_summed_before_comparing():
    cand = pd.concat([REF, df([("Revenue", "B1", 0.0)])])
    cand.iloc[0, 2] = 60.0
    cand.iloc[-1, 2] = 40.0
    r = compare(REF, cand, keys=["line", "branch"], value="amount")
    assert r.ok


def test_tolerances():
    cand = REF.copy()
    cand.loc[1, "amount"] = 201.0
    assert not compare(REF, cand, keys=["line", "branch"], value="amount").ok
    assert compare(REF, cand, keys=["line", "branch"], value="amount", abs_tolerance=1.0).ok
    assert compare(REF, cand, keys=["line", "branch"], value="amount", rel_tolerance=0.01).ok


def test_tolerance_boundary_is_inclusive():
    cand = REF.copy()
    cand.loc[1, "amount"] = 200.01
    assert compare(REF, cand, keys=["line", "branch"], value="amount", abs_tolerance=0.01).ok


def test_top_cells_and_pareto():
    cand = REF.copy()
    cand.loc[0, "amount"] = 190.0  # +90
    cand.loc[3, "amount"] = -40.0  # -10
    r = compare(REF, cand, keys=["line", "branch"], value="amount")
    top = r.top_cells(2)
    assert top.iloc[0]["abs_diff"] == pytest.approx(90)
    assert top.iloc[0]["share"] == pytest.approx(0.9)
    assert r.cells_to_explain(0.8) == 1


def test_keys_are_trimmed_and_text():
    cand = REF.copy()
    cand["branch"] = cand["branch"] + "  "
    assert compare(REF, cand, keys=["line", "branch"], value="amount").ok


def test_validation_errors():
    with pytest.raises(ValueError):
        compare(REF, REF, keys=[], value="amount")
    with pytest.raises(ValueError):
        compare(REF, REF, keys=["line"], value="amount", group_by=["branch"])
    with pytest.raises(ValueError):
        compare(REF, REF.drop(columns="amount"), keys=["line"], value="amount")


def test_markdown_report():
    cand = REF.copy()
    cand.loc[2, "amount"] = -60.0
    cand.loc[3, "amount"] = -20.0
    text = to_markdown(compare(REF, cand, keys=["line", "branch"], value="amount", group_by=["line"]))
    assert "FAIL" in text
    assert "Gross error" in text
    assert "100.00%" in text  # freight fully hidden by cancellation


def test_cli_exit_codes(tmp_path):
    ref = tmp_path / "ref.csv"
    cand = tmp_path / "cand.csv"
    REF.to_csv(ref, index=False)
    bad = REF.copy()
    bad.loc[0, "amount"] = 101.0
    bad.to_csv(cand, index=False)
    args = [str(ref), str(cand), "--keys", "line,branch", "--value", "amount"]
    assert main(args) == 1
    assert main([*args, "--max-error-rate", "0.01"]) == 0
    REF.to_csv(cand, index=False)
    assert main([*args, "--report", str(tmp_path / "r.md")]) == 0
    assert (tmp_path / "r.md").read_text().startswith("# Gross error report")
