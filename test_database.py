"""Tests using a temporary database, without modifying real data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from database import init_db, save_logs, save_analysis, get_counts, get_files, get_logs, get_analyses
from log_parser import DEFAULT_LOG, parse_logs


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / "test.db"
        self.raw = DEFAULT_LOG.read_bytes()
        self.records = parse_logs(self.raw.decode("utf-8"))
        init_db(self.db)

    def test_create_database(self):
        self.assertTrue(self.db.is_file())
        self.assertEqual(get_counts(self.db), {"files": 0, "logs": 0, "analyses": 0})

    def test_save_and_retrieve(self):
        file_id, added = save_logs("sample.log", self.raw, self.records, self.db)
        self.assertEqual(added, 50)
        self.assertEqual(len(get_logs(file_id, self.db)), 50)
        self.assertEqual(get_files(self.db)[0]["filename"], "sample.log")

    def test_duplicate_file(self):
        first, _ = save_logs("sample.log", self.raw, self.records, self.db)
        second, added = save_logs("same.log", self.raw, self.records, self.db)
        self.assertEqual(first, second)
        self.assertEqual(added, 0)
        self.assertEqual(get_counts(self.db)["logs"], 50)

    def test_save_analysis(self):
        line = self.records[0]["line_number"]
        analysis_id = save_analysis("sample.log", self.raw, self.records, [line], "test-model",
                                    "Sample AI response", self.db)
        file_id = get_files(self.db)[0]["id"]
        self.assertEqual(get_counts(self.db), {"files": 1, "logs": 50, "analyses": 1})
        analysis = get_analyses(file_id, self.db)[0]
        self.assertEqual(analysis["id"], analysis_id)
        self.assertEqual(analysis["analysis"], "Sample AI response")
        self.assertEqual(analysis["selected_lines"], f"[{line}]")

    def test_invalid_analysis(self):
        with self.assertRaises(ValueError):
            save_analysis("sample.log", self.raw, self.records, [99999], "test-model", "test", self.db)
        self.assertEqual(get_counts(self.db)["logs"], 0)


if __name__ == "__main__":
    unittest.main()
