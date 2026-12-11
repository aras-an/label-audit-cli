import json
import tempfile
import unittest
from pathlib import Path

from labelaudit import main


class CliErrorTest(unittest.TestCase):
    def write_text(self, directory: str, body: str) -> Path:
        path = Path(directory) / 'bad.jsonl'
        path.write_text(body, encoding='utf-8')
        return path

    def test_invalid_json_returns_two(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_text(directory, '{bad json' + chr(10))
            self.assertEqual(main([str(path)]), 2)

    def test_missing_label_returns_two(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_text(directory, json.dumps({'text': 'only text'}) + chr(10))
            self.assertEqual(main([str(path)]), 2)


if __name__ == '__main__':
    unittest.main()
