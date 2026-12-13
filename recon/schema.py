"""Schema definition loaded from a small JSON file, so rules live outside the code."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

TYPES = {"string", "integer", "decimal", "date"}


@dataclass
class Column:
    name: str
    type: str = "string"
    required: bool = True
    allowed: list[str] | None = None
    min: float | None = None
    max: float | None = None
    date_format: str = "%Y-%m-%d"

    def __post_init__(self) -> None:
        if self.type not in TYPES:
            raise ValueError(f"{self.name}: unknown type {self.type!r}, expected one of {sorted(TYPES)}")


@dataclass
class Schema:
    columns: list[Column]
    key: list[str] = field(default_factory=list)
    amount_column: str | None = None
    group_column: str | None = None

    @property
    def names(self) -> list[str]:
        return [c.name for c in self.columns]

    @classmethod
    def from_file(cls, path: str | Path) -> "Schema":
        raw = json.loads(Path(path).read_text())
        schema = cls(
            columns=[Column(**c) for c in raw["columns"]],
            key=raw.get("key", []),
            amount_column=raw.get("amount_column"),
            group_column=raw.get("group_column"),
        )
        unknown = set(schema.key) - set(schema.names)
        if unknown:
            raise ValueError(f"key refers to unknown columns: {sorted(unknown)}")
        return schema
