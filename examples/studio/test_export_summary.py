"""Markdown summary is generated only from the verified, fixed report vocabulary."""
from contextlib import redirect_stdout, redirect_stderr
import io
from pathlib import Path
import shutil
import tempfile
import unittest

from examples.studio.export_summary import export, main

DOCS = Path(__file__).resolve().parents[2] / "docs"


class SummaryTests(unittest.TestCase):
    def test_passing_and_extended_collections(self):
        for name, count in (("studio-demo", 36), ("studio-extended-demo", 47)):
            text = export(DOCS / name)
            self.assertIn("Collection status: **PASS**", text)
            self.assertIn(f"Recorded checks: {count}", text)
            self.assertNotIn("Needs attention", text)
            self.assertNotIn(str(DOCS), text)
            self.assertIn("not execution provenance", text)

    def test_authored_failure_details(self):
        text = export(DOCS / "studio-attention-demo")
        self.assertIn("Collection status: **ERROR**", text)
        self.assertIn("Recorded checks: 30 · Passed: 29 · Failed: 1", text)
        self.assertIn("Climate recovery | ERROR | 0/0", text)
        self.assertIn("measurement change: expectation mismatch", text)
        self.assertIn("Environment: stage execution failed", text)
        self.assertEqual(text.count("Suggested next step:"), 2)
        self.assertNotIn("string temperature: expectation mismatch", text)
        self.assertNotIn(str(DOCS), text)

    def test_output_exclusive_and_failure_status_does_not_change_export_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "summary.md"
            args = [str(DOCS / "studio-attention-demo"), "--output", str(out)]
            self.assertEqual(main(args), 0)
            original = out.read_bytes()
            with redirect_stderr(io.StringIO()) as stderr:
                self.assertEqual(main(args), 2)
            self.assertNotIn(tmp, stderr.getvalue())
            self.assertEqual(out.read_bytes(), original)

    def test_tamper_refused_before_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "private-input"
            shutil.copytree(DOCS / "studio-demo", root)
            with (root / "dashboard.html").open("ab") as f:
                f.write(b"tamper")
            target = Path(tmp) / "summary.md"
            with redirect_stderr(io.StringIO()) as stderr, redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(main([str(root), "--output", str(target)]), 2)
            self.assertFalse(target.exists())
            self.assertNotIn(tmp, stderr.getvalue())
            self.assertEqual(stdout.getvalue(), "")
