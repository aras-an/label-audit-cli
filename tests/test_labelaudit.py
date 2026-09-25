import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from audit_store import AuditStore
from labelaudit import main


class AuditStoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = AuditStore()

    def tearDown(self) -> None:
        self.store.close()

    def test_normalize_text(self) -> None:
        self.assertEqual(self.store.normalize_text('  Hello\nWorld  '), 'hello world')

    def test_rare_labels(self) -> None:
        for label in ['cat', 'cat', 'dog']:
            self.store.add({'text': label + ' row', 'label': label})
        self.assertEqual(self.store.label_counts(), [('dog', 1), ('cat', 2)])
        self.assertEqual(self.store.rare_labels(2), [('dog', 1)])

    def test_conflicts_group_normalized_text(self) -> None:
        self.store.add({'text': 'Reset  password', 'label': 'account'})
        self.store.add({'text': 'reset password', 'label': 'billing'})
        self.store.add({'text': 'reset password', 'label': 'billing'})
        conflicts = self.store.conflicts()
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0]['labels'], ['account', 'billing'])
        self.assertEqual(conflicts[0]['rows'], 3)


class CliTest(unittest.TestCase):
    def write_jsonl(self, directory: str, rows: list[dict]) -> Path:
        path = Path(directory) / 'train.jsonl'
        with path.open('w', encoding='utf-8') as handle:
            for row in rows:
                handle.write(json.dumps(row) + chr(10))
        return path

    def test_main_reports_rare_and_conflicts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_jsonl(directory, [
                {'text': 'Reset password', 'label': 'account'},
                {'text': 'reset password', 'label': 'billing'},
                {'text': 'Invoice copy', 'label': 'billing'},
            ])
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([str(path), '--min-count', '2'])
            self.assertEqual(code, 1)
            self.assertIn('rare labels (<2):', output.getvalue())
            self.assertIn('conflicting duplicate texts:', output.getvalue())

    def test_main_returns_zero_for_clean_data(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_jsonl(directory, [
                {'text': 'one', 'label': 'a'},
                {'text': 'two', 'label': 'b'},
            ])
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([str(path), '--min-count', '1'])
            self.assertEqual(code, 0)
            self.assertIn('rare labels: none', output.getvalue())

    def test_main_returns_two_for_missing_fields(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_jsonl(directory, [{'text': 'no label'}])
            code = main([str(path)])
            self.assertEqual(code, 2)


if __name__ == '__main__':
    unittest.main()
