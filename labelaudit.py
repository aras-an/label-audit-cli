from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Iterator

from audit_store import AuditStore


def iter_records(path: Path) -> Iterator[dict]:
    with path.open('r', encoding='utf-8') as handle:
        for line_no, line in enumerate(handle, 1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                record = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f'{path}:{line_no}: invalid JSON: {exc.msg}') from exc
            if not isinstance(record, dict):
                raise ValueError(f'{path}:{line_no}: record must be an object')
            if 'text' not in record or 'label' not in record:
                raise ValueError(f'{path}:{line_no}: record needs text and label')
            yield record


def audit_file(path: Path, min_count: int, db_path: str, limit: int) -> dict:
    with AuditStore(db_path) as store:
        for record in iter_records(path):
            store.add(record)
        return {
            'records': store.count(),
            'labels': len(store.label_counts()),
            'rare': store.rare_labels(min_count),
            'conflicts': store.conflicts(limit),
        }


def format_report(summary: dict, min_count: int) -> str:
    lines = ['records: ' + str(summary['records']), 'labels: ' + str(summary['labels'])]
    if summary['rare']:
        lines.append('rare labels (<' + str(min_count) + '):')
        for label, count in summary['rare']:
            lines.append('  ' + label + ': ' + str(count))
    else:
        lines.append('rare labels: none')
    if summary['conflicts']:
        lines.append('conflicting duplicate texts:')
        for conflict in summary['conflicts']:
            labels = ', '.join(conflict['labels'])
            lines.append('  ' + conflict['text_hash'][:10] + ' ' + labels + ' (' + str(conflict['rows']) + ' rows)')
    else:
        lines.append('conflicting duplicate texts: none')
    return chr(10).join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='labelaudit', description='Audit JSONL classification labels.')
    parser.add_argument('jsonl', type=Path, help='JSONL file with text and label fields')
    parser.add_argument('--min-count', type=int, default=20, help='labels below this count are rare')
    parser.add_argument('--db', default=':memory:', help='SQLite database path')
    parser.add_argument('--limit', type=int, default=20, help='maximum conflict groups to show')
    parser.add_argument('--json', action='store_true', help='print the report as JSON')
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        summary = audit_file(args.jsonl, args.min_count, args.db, args.limit)
    except (OSError, ValueError) as exc:
        print('labelaudit: ' + str(exc), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(summary, indent=2, sort_keys=True))
    else:
        print(format_report(summary, args.min_count))
    return 1 if summary['rare'] or summary['conflicts'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
