from pathlib import Path

from recon.cli import main

EX = Path(__file__).resolve().parent.parent / "examples"


def test_example_run_writes_outputs_and_flags_missing_branch(tmp_path):
    code = main(["--input", str(EX / "input"), "--schema", str(EX / "schema.json"),
                 "--controls", str(EX / "controls.csv"), "--out", str(tmp_path)])
    assert code == 1                                  # east branch file never arrived
    for name in ["clean.csv", "rejected.csv", "reconciliation.csv", "report.md"]:
        assert (tmp_path / name).exists()
    assert "MISSING" in (tmp_path / "report.md").read_text()
