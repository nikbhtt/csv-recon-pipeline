# CSV / Excel validation and reconciliation pipeline

Incoming data files are rarely clean. This tool takes a folder of CSV or Excel
files, checks every row against rules kept in a JSON schema, and splits the data
into **clean rows ready to load** and **rejected rows with every reason listed**.
It then compares what arrived with the sender's control totals, so a missing
file or a short delivery is caught before anyone reports on it.

## What it checks

- Required columns and blank required values
- Types: integer, decimal (thousand separators handled), date with a set format
- Allowed values (for example branch must be north, south or east)
- Min / max ranges (no negative amounts, quantity at least 1)
- Duplicate business keys, flagging every copy rather than silently keeping one
- Missing or unexpected columns per file
- Header clean-up: `Invoice ID` and `invoice_id` are treated the same

Rejected rows keep their original values, the source file name and the line
number you would see in Excel, so the sender can fix them quickly.

## Reconciliation

Given a controls file (`group, expected_rows, expected_amount`), each group gets a status:

| Status            | Meaning                                                      |
|-------------------|--------------------------------------------------------------|
| `OK`              | Rows and amount match, nothing rejected                      |
| `OK_WITH_REJECTS` | Totals match but some rows failed validation                 |
| `MISMATCH`        | Row count or amount differs from what the sender declared    |
| `MISSING`         | Expected data never arrived                                  |
| `UNEXPECTED`      | Data arrived for a group that wasn't in the controls         |

The command exits with code 1 when anything is `MISMATCH`, `MISSING` or
`UNEXPECTED`, so a scheduler or CI job can alert on it.

## Run the example

```bash
pip install -r requirements.txt
python -m recon.cli --input examples/input --schema examples/schema.json \
                     --controls examples/controls.csv --out out
```

Outputs in `out/`: `clean.csv`, `rejected.csv`, `reconciliation.csv` and `report.md`.

Part of the example report:

```
Files: 2  |  Loaded rows: 4  |  Rejected rows: 4

| branch | status          | expected_rows | rows_received | ... | amount_diff |
|--------|-----------------|---------------|---------------|-----|-------------|
| east   | MISSING         | 2             | 0             | ... | -500.0      |
| north  | OK_WITH_REJECTS | 4             | 4             | ... | 0.0         |

Most common rejection reasons
- duplicate key invoice_id: 2
- amount: below 0: 1
- invoice_date: not a date (%Y-%m-%d): 1
```

## Schema format

```json
{
  "key": ["invoice_id"],
  "group_column": "branch",
  "amount_column": "amount",
  "columns": [
    {"name": "invoice_id", "type": "string"},
    {"name": "branch", "type": "string", "allowed": ["north", "south", "east"]},
    {"name": "invoice_date", "type": "date"},
    {"name": "amount", "type": "decimal", "min": 0},
    {"name": "notes", "type": "string", "required": false}
  ]
}
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

## Limits and next steps

- Duplicate keys are checked within each file; a cross-file check is a small addition
- For large files, the same rules map directly onto PySpark or DuckDB
- Loading the clean output into a database (Postgres, Azure SQL) is one extra step
