import pandas as pd

from recon.reconcile import reconcile


def test_statuses():
    valid = pd.DataFrame({"branch": ["n", "n", "s", "x"], "amount": [10.0, 5.0, 7.0, 1.0]})
    rejected = pd.DataFrame({"branch": ["s"], "amount": ["3"]})
    controls = pd.DataFrame({"branch": ["n", "s", "e"], "expected_rows": [2, 3, 1], "expected_amount": [15, 10, 4]})
    r = reconcile(valid, rejected, controls, "branch", "amount").set_index("branch")["status"].to_dict()
    assert r == {"n": "OK", "s": "MISMATCH", "e": "MISSING", "x": "UNEXPECTED"}


def test_rejects_are_counted_towards_what_was_received():
    valid = pd.DataFrame({"branch": ["n"], "amount": [10.0]})
    rejected = pd.DataFrame({"branch": ["n"], "amount": ["5"]})
    controls = pd.DataFrame({"branch": ["n"], "expected_rows": [2], "expected_amount": [15]})
    row = reconcile(valid, rejected, controls, "branch", "amount").iloc[0]
    assert row["status"] == "OK_WITH_REJECTS" and row["amount_diff"] == 0
