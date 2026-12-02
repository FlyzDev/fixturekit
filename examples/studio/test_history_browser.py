from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from examples.studio.history import add
from examples.studio.history_browser import build

DOCS = Path(__file__).resolve().parents[2] / "docs"


class BrowserTests(unittest.TestCase):
    def test_both_directions_and_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "history"
            add(root, "baseline", DOCS / "studio-demo")
            add(root, "current", DOCS / "studio-attention-demo")
            add(root, "extended", DOCS / "studio-extended-demo")
            out = Path(tmp) / "browse"
            self.assertEqual(build(root, "all", out), (2, 2))
            self.assertEqual({p.name for p in out.iterdir()}, {"index.html", "compare-1-2.html", "compare-2-1.html"})
            index = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn('href="compare-1-2.html"', index)
            self.assertNotIn("extended", index)
            self.assertIn("Baseline: baseline", index)
            self.assertIn("Regression", (out / "compare-1-2.html").read_text(encoding="utf-8"))
            self.assertIn("Execution recovered", (out / "compare-2-1.html").read_text(encoding="utf-8"))
            self.assertNotIn(tmp, index)
            with self.assertRaises(FileExistsError):
                build(root, "all", out)

    def test_limit_and_inside_history_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "history"
            for name in ("a", "b"):
                add(root, name, DOCS / "studio-demo")
            out = Path(tmp) / "browse"
            with patch("examples.studio.history_browser.MAX_BROWSER_SNAPSHOTS", 1):
                with self.assertRaises(ValueError):
                    build(root, "all", out)
            self.assertFalse(out.exists())
            with self.assertRaises(ValueError):
                build(root, "all", root / "browse")

    def test_tamper_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "history"
            for name in ("a", "b"):
                add(root, name, DOCS / "studio-demo")
            with (root / "a" / "dashboard.html").open("ab") as f:
                f.write(b"tamper")
            out = Path(tmp) / "browse"
            with self.assertRaises(ValueError):
                build(root, "all", out)
            self.assertFalse(out.exists())
