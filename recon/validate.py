"""Row-level validation. Every rejected row keeps all of its reasons, not just the first one."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .schema import Schema


@dataclass
class ValidationResult:
    valid: pd.DataFrame
    rejected: pd.DataFrame          # original columns + source_file + row_number + reasons
    missing_columns: list[str]
    extra_columns: list[str]


def read_any(path: Path) -> pd.DataFrame:
    if path.suffix.lower() in {".xlsx", ".xls"}:
        df = pd.read_excel(path, dtype=str)
    else:
        df = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    return df.apply(lambda s: s.str.strip() if s.dtype == object else s)


def validate(df: pd.DataFrame, schema: Schema, source: str = "") -> ValidationResult:
    missing = [c for c in schema.names if c not in df.columns]
    extra = [c for c in df.columns if c not in schema.names]
    df = df.copy()
    df.insert(0, "row_number", range(2, len(df) + 2))   # matches the line number a user sees in Excel
    df.insert(0, "source_file", source)
    raw = df.copy()                                    # rejected rows keep the values exactly as received
    reasons = pd.Series([[] for _ in range(len(df))], index=df.index)

    def flag(mask: pd.Series, message: str) -> None:
        for i in df.index[mask.fillna(False)]:
            reasons[i].append(message)

    for col in schema.columns:
        if col.name not in df.columns:
            continue
        s = df[col.name]
        blank = s.isna() | (s.astype(str).str.len() == 0)
        if col.required:
            flag(blank, f"{col.name}: required")
        present = ~blank

        if col.type in {"integer", "decimal"}:
            cleaned = s.str.replace(",", "", regex=False)
            num = pd.to_numeric(cleaned, errors="coerce")
            flag(present & num.isna(), f"{col.name}: not a number")
            if col.type == "integer":
                flag(present & num.notna() & (num % 1 != 0), f"{col.name}: not a whole number")
            if col.min is not None:
                flag(num < col.min, f"{col.name}: below {col.min}")
            if col.max is not None:
                flag(num > col.max, f"{col.name}: above {col.max}")
            df[col.name] = num
        elif col.type == "date":
            parsed = pd.to_datetime(s, format=col.date_format, errors="coerce")
            flag(present & parsed.isna(), f"{col.name}: not a date ({col.date_format})")
            df[col.name] = parsed.dt.date

        if col.allowed is not None:
            flag(present & ~s.isin(col.allowed), f"{col.name}: not one of {col.allowed}")

    if schema.key and not set(schema.key) - set(df.columns):
        dupes = df.duplicated(subset=schema.key, keep=False) & df[schema.key].notna().all(axis=1)
        flag(dupes, f"duplicate key {'+'.join(schema.key)}")

    bad = reasons.map(bool)
    rejected = raw[bad].copy()
    rejected["reasons"] = reasons[bad].map("; ".join)
    return ValidationResult(df[~bad].reset_index(drop=True), rejected.reset_index(drop=True), missing, extra)
