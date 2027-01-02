"""Run with python -m unittest -v."""
import io
import json
import unittest
from unittest.mock import patch, MagicMock

from log_parser import DEFAULT_LOG, parse_logs, summarize
from ai_analyzer import analyze_logs, MAX_LOGS


class AnalyzerTests(unittest.TestCase):
    def test_sample(self):
        records = parse_logs(DEFAULT_LOG.read_text(encoding="utf-8"))
        summary = summarize(records)
        self.assertEqual(summary["total"], 50)
        self.assertEqual(summary["parsed"], 50)
        self.assertEqual(records[0]["pid"], 1201)
        self.assertEqual(records[0]["category"], "Authentication / Security")

    def test_parser_fallback(self):
        records = parse_logs("# header\n\nDec  1 09:00:00 host kernel: Out of memory\nunknown")
        self.assertEqual(records[0]["severity"], "Critical")
        self.assertIsNone(records[0]["pid"])
        self.assertFalse(records[1]["parsed"])
        self.assertEqual(records[1]["line_number"], 4)

    @patch("ai_analyzer.build_opener")
    def test_ai_request(self, mock_opener):
        rec = parse_logs("Dec 10 09:00:01 host kernel: No space left on device")
        opener = mock_opener.return_value
        opener.open.return_value.__enter__.return_value = io.BytesIO(
            b'{"response":"Check filesystem utilization."}'
        )
        self.assertEqual(analyze_logs(rec), "Check filesystem utilization.")
        request = opener.open.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/generate")
        self.assertFalse(payload["stream"])
        self.assertIn("No space left on device", payload["prompt"])

    def test_ai_selection_limit(self):
        with self.assertRaises(ValueError):
            analyze_logs([])
        with self.assertRaises(ValueError):
            analyze_logs([{}] * (MAX_LOGS + 1))


if __name__ == "__main__":
    unittest.main()
