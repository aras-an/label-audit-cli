# label-audit-cli

A small audit tool for JSONL classification data. It counts labels, flags
classes below a minimum count, and finds the same normalized text carrying
different labels. Rows are loaded into SQLite so larger files stay off the
Python heap.

## Quick start

```bash
python labelaudit.py train.jsonl --min-count 20
```

The command exits 1 when it finds rare labels or conflicting duplicates, so it
can gate a dataset check in CI.

## Flags

| Flag | Default | Meaning |
| --- | --- | --- |
| `jsonl` | required | Input file with one JSON object per line. |
| `--min-count` | `20` | Labels with fewer rows are reported as rare. |
| `--db` | `:memory:` | SQLite path for the audit store. |
| `--limit` | `20` | Maximum number of conflict groups to print. |
| `--json` | off | Print the full report as JSON. |

Each input row needs at least `text` and `label` fields. An optional `id`
field is stored with the row for reference.

## Sample input

```json
{"id": "r1", "text": "Reset my password", "label": "account"}
{"id": "r2", "text": "Reset my password", "label": "billing"}
{"id": "r3", "text": "Where is my invoice?", "label": "billing"}
```

## Sample output

```text
records: 3
labels: 2
rare labels (<20):
  account: 1
  billing: 2
conflicting duplicate texts:
  5f0c1e9a2b reset my password (2 rows)
```

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | No rare labels and no conflicts. |
| `1` | At least one rare label or conflict was found. |
| `2` | Bad arguments, unreadable file, or invalid JSONL. |

## Tests

```bash
python -m unittest discover -s tests -v
```

The tests use temporary SQLite files and do not touch the network.
