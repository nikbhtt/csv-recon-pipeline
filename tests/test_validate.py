import pandas as pd

from recon.schema import Column, Schema
from recon.validate import validate

SCHEMA = Schema(
    columns=[
        Column("id"),
        Column("branch", allowed=["north", "south"]),
        Column("day", type="date"),
        Column("amount", type="decimal", min=0),
        Column("qty", type="integer", min=1),
        Column("notes", required=False),
    ],
    key=["id"],
)


def frame(rows):
    return pd.DataFrame(rows, columns=["id", "branch", "day", "amount", "qty", "notes"], dtype=str)


def test_clean_rows_pass_and_are_typed():
    r = validate(frame([["A1", "north", "2026-01-05", "1,200.50", "3", None]]), SCHEMA)
    assert len(r.valid) == 1 and r.rejected.empty
    assert r.valid.loc[0, "amount"] == 1200.50


def test_every_problem_is_reported_on_the_row():
    r = validate(frame([["A1", "west", "2026-02-30", "-5", "1.5", None]]), SCHEMA)
    reasons = r.rejected.loc[0, "reasons"]
    for expected in ["branch: not one of", "day: not a date", "amount: below 0", "qty: not a whole number"]:
        assert expected in reasons


def test_rejected_rows_keep_original_values_and_line_numbers():
    r = validate(frame([["A1", "north", "2026-01-01", "1", "1", None],
                        ["A2", "north", "31/01/2026", "1", "1", None]]), SCHEMA, source="f.csv")
    row = r.rejected.iloc[0]
    assert row["day"] == "31/01/2026" and row["row_number"] == 3 and row["source_file"] == "f.csv"


def test_duplicate_keys_are_rejected_both_times():
    r = validate(frame([["A1", "north", "2026-01-01", "1", "1", None]] * 2), SCHEMA)
    assert len(r.rejected) == 2 and r.valid.empty


def test_optional_blank_is_fine_but_required_blank_is_not():
    r = validate(frame([["A1", "north", "2026-01-01", "1", "1", ""], ["", "north", "2026-01-01", "1", "1", ""]]), SCHEMA)
    assert len(r.valid) == 1
    assert "id: required" in r.rejected.loc[0, "reasons"]


def test_missing_and_extra_columns_reported():
    df = frame([["A1", "north", "2026-01-01", "1", "1", None]]).drop(columns=["qty"]).assign(extra="x")
    r = validate(df, SCHEMA)
    assert r.missing_columns == ["qty"] and r.extra_columns == ["extra"]
