from contextlib import redirect_stderr
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from examples.studio.github_summary import main

DOCS = Path(__file__).resolve().parents[2] / "docs"


class GithubSummaryTests(unittest.TestCase):
    def test_appends_without_overwriting(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "summary"
            dest.write_bytes(b"Previous step\n")
            with patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(dest)}):
                self.assertEqual(main([str(DOCS / "studio-demo")]), 0)
                self.assertEqual(main([str(DOCS / "studio-attention-demo")]), 0)
            text = dest.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("Previous step\n"))
            self.assertIn("Collection status: **PASS**", text)
            self.assertIn("Collection status: **ERROR**", text)
            self.assertIn("Needs attention", text)
            self.assertNotIn(tmp, text)

    def test_missing_collection_fails_with_fixed_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "summary"
            with patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(dest)}), \
                    redirect_stderr(io.StringIO()) as err:
                self.assertEqual(main([str(Path(tmp) / "missing")]), 2)
            self.assertIn("No verified complete collection", dest.read_text(encoding="utf-8"))
            self.assertNotIn(tmp, err.getvalue())
            self.assertNotIn(tmp, dest.read_text(encoding="utf-8"))

    def test_missing_destination_fails(self):
        with patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": ""}), \
                redirect_stderr(io.StringIO()):
            self.assertEqual(main([str(DOCS / "studio-demo")]), 2)
