"""Compare what arrived with what the sender said they sent (control totals)."""
from __future__ import annotations

import pandas as pd


def reconcile(valid: pd.DataFrame, rejected: pd.DataFrame, controls: pd.DataFrame,
              group: str, amount: str, tolerance: float = 0.01) -> pd.DataFrame:
    """controls has columns: <group>, expected_rows, expected_amount."""
    def summarise(df: pd.DataFrame, suffix: str) -> pd.DataFrame:
        if df.empty:
            return pd.DataFrame(columns=[group, f"rows_{suffix}", f"amount_{suffix}"])
        amt = pd.to_numeric(df[amount], errors="coerce").fillna(0)
        out = df.assign(_amt=amt).groupby(group).agg(**{f"rows_{suffix}": (group, "size"), f"amount_{suffix}": ("_amt", "sum")})
        return out.reset_index()

    report = (controls.merge(summarise(valid, "loaded"), on=group, how="outer")
                      .merge(summarise(rejected, "rejected"), on=group, how="left"))
    for c in ["expected_rows", "expected_amount", "rows_loaded", "amount_loaded", "rows_rejected", "amount_rejected"]:
        report[c] = pd.to_numeric(report[c], errors="coerce").fillna(0)
    report["rows_received"] = report["rows_loaded"] + report["rows_rejected"]
    report["row_diff"] = report["rows_received"] - report["expected_rows"]
    report["amount_diff"] = (report["amount_loaded"] + report["amount_rejected"] - report["expected_amount"]).round(2)

    def status(r: pd.Series) -> str:
        if r["expected_rows"] == 0 and r["rows_received"] > 0:
            return "UNEXPECTED"
        if r["rows_received"] == 0:
            return "MISSING"
        if r["row_diff"] != 0 or abs(r["amount_diff"]) > tolerance:
            return "MISMATCH"
        if r["rows_rejected"] > 0:
            return "OK_WITH_REJECTS"
        return "OK"

    report["status"] = report.apply(status, axis=1)
    for c in ["expected_rows", "rows_received", "rows_loaded", "rows_rejected", "row_diff"]:
        report[c] = report[c].astype(int)
    for c in ["expected_amount", "amount_loaded", "amount_rejected", "amount_diff"]:
        report[c] = report[c].round(2)
    cols = [group, "status", "expected_rows", "rows_received", "rows_loaded", "rows_rejected",
            "row_diff", "expected_amount", "amount_loaded", "amount_rejected", "amount_diff"]
    return report[cols].sort_values(group).reset_index(drop=True)
