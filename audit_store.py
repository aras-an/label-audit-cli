from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

SCHEMA = '''
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    record_id TEXT,
    text_hash TEXT NOT NULL,
    label TEXT NOT NULL,
    sample TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_entries_label ON entries(label);
CREATE INDEX IF NOT EXISTS idx_entries_hash ON entries(text_hash);
'''


class AuditStore:
    def __init__(self, path: str | Path = ':memory:') -> None:
        self.conn = sqlite3.connect(str(path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> 'AuditStore':
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    @staticmethod
    def normalize_text(text: str) -> str:
        return ' '.join(str(text).split()).lower()

    @staticmethod
    def digest(text: str) -> str:
        return hashlib.sha256(text.encode('utf-8')).hexdigest()

    def add(self, record: dict) -> None:
        label = str(record.get('label', '')).strip()
        text = str(record.get('text', '')).strip()
        if not label:
            raise ValueError('record has no label')
        if not text:
            raise ValueError('record has no text')
        normalized = self.normalize_text(text)
        self.conn.execute(
            'INSERT INTO entries (record_id, text_hash, label, sample) VALUES (?, ?, ?, ?)',
            (record.get('id'), self.digest(normalized), label, text[:160]),
        )

    def count(self) -> int:
        row = self.conn.execute('SELECT COUNT(*) FROM entries').fetchone()
        return int(row[0])

    def label_counts(self) -> list[tuple[str, int]]:
        rows = self.conn.execute(
            'SELECT label, COUNT(*) AS n FROM entries GROUP BY label ORDER BY n ASC, label ASC'
        ).fetchall()
        return [(str(row['label']), int(row['n'])) for row in rows]

    def rare_labels(self, min_count: int) -> list[tuple[str, int]]:
        if min_count < 1:
            raise ValueError('min_count must be at least 1')
        rows = self.conn.execute(
            'SELECT label, COUNT(*) AS n FROM entries '
            'GROUP BY label HAVING COUNT(*) < ? ORDER BY n ASC, label ASC',
            (min_count,),
        ).fetchall()
        return [(str(row['label']), int(row['n'])) for row in rows]

    def conflicts(self, limit: int = 20) -> list[dict]:
        if limit < 1:
            raise ValueError('limit must be at least 1')
        rows = self.conn.execute(
            'SELECT text_hash, MIN(sample) AS sample, COUNT(*) AS rows, '
            'COUNT(DISTINCT label) AS label_count, '
            'GROUP_CONCAT(DISTINCT label) AS labels '
            'FROM entries GROUP BY text_hash '
            'HAVING COUNT(DISTINCT label) > 1 '
            'ORDER BY label_count DESC, rows DESC, text_hash ASC LIMIT ?',
            (limit,),
        ).fetchall()
        conflicts = []
        for row in rows:
            labels = sorted(str(row['labels']).split(','))
            conflicts.append({
                'text_hash': str(row['text_hash']),
                'sample': str(row['sample']),
                'rows': int(row['rows']),
                'labels': labels,
            })
        return conflicts
