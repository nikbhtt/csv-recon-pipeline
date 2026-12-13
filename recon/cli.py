"""Command line entry point: python -m recon.cli --input examples/input --schema ... --controls ... --out out/"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from .reconcile import reconcile
from .schema import Schema
from .validate import read_any, validate


def _md_table(df: pd.DataFrame) -> list[str]:
    head = "| " + " | ".join(df.columns) + " |"
    sep = "|" + "|".join("---" for _ in df.columns) + "|"
    rows = ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return [head, sep, *rows]


def run(input_dir: Path, schema_path: Path, controls_path: Path | None, out: Path) -> int:
    schema = Schema.from_file(schema_path)
    files = sorted(p for p in input_dir.iterdir() if p.suffix.lower() in {".csv", ".xlsx", ".xls"})
    if not files:
        print(f"No CSV/Excel files in {input_dir}", file=sys.stderr)
        return 2

    valid_parts, rejected_parts, file_lines = [], [], []
    for path in files:
        result = validate(read_any(path), schema, source=path.name)
        valid_parts.append(result.valid)
        rejected_parts.append(result.rejected)
        note = ""
        if result.missing_columns:
            note += f" missing columns: {', '.join(result.missing_columns)};"
        if result.extra_columns:
            note += f" extra columns ignored: {', '.join(result.extra_columns)};"
        file_lines.append(f"- {path.name}: {len(result.valid)} loaded, {len(result.rejected)} rejected.{note}")

    valid = pd.concat(valid_parts, ignore_index=True)
    rejected = pd.concat(rejected_parts, ignore_index=True)
    out.mkdir(parents=True, exist_ok=True)
    valid.drop(columns=["row_number"]).to_csv(out / "clean.csv", index=False)
    rejected.to_csv(out / "rejected.csv", index=False)

    lines = ["# Load report", "", f"Files: {len(files)}  |  Loaded rows: {len(valid)}  |  Rejected rows: {len(rejected)}", "", *file_lines]
    exit_code = 0
    if controls_path and schema.group_column and schema.amount_column:
        recon = reconcile(valid, rejected, pd.read_csv(controls_path), schema.group_column, schema.amount_column)
        recon.to_csv(out / "reconciliation.csv", index=False)
        lines += ["", "## Reconciliation against control totals", "", *_md_table(recon)]
        if recon["status"].isin(["MISMATCH", "MISSING", "UNEXPECTED"]).any():
            exit_code = 1
    if len(rejected):
        top = rejected["reasons"].str.split("; ").explode().value_counts().head(10)
        lines += ["", "## Most common rejection reasons", "", *[f"- {r}: {n}" for r, n in top.items()]]
    (out / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return exit_code


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, required=True, help="folder with CSV/Excel files")
    p.add_argument("--schema", type=Path, required=True, help="JSON schema file")
    p.add_argument("--controls", type=Path, help="CSV of expected rows/amounts per group")
    p.add_argument("--out", type=Path, default=Path("out"))
    a = p.parse_args(argv)
    return run(a.input, a.schema, a.controls, a.out)


if __name__ == "__main__":
    raise SystemExit(main())
