from pathlib import Path
import shutil
import tempfile
import unittest

from examples.studio.desktop import inspect_collection, save_dashboard, save_comparison, save_new

DOCS = Path(__file__).resolve().parents[2] / "docs"


class DesktopTests(unittest.TestCase):
    def test_verified_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = DOCS / "studio-demo"
            current = DOCS / "studio-attention-demo"
            self.assertIn("Collection status: **PASS**", inspect_collection(source))
            self.assertIn("Collection status: **ERROR**", inspect_collection(current))
            out = root / "dashboard.html"
            save_dashboard(current, out)
            self.assertEqual(out.read_bytes(), (current / "dashboard.html").read_bytes())
            comparison = root / "comparison.html"
            save_comparison(source, current, comparison)
            self.assertIn("New execution error", comparison.read_text(encoding="utf-8"))
            with self.assertRaises(FileExistsError):
                save_dashboard(source, out)
            with self.assertRaises(FileExistsError):
                save_comparison(current, source, comparison)
            summary = root / "summary.md"
            save_new(summary, inspect_collection(current))
            with self.assertRaises(FileExistsError):
                save_new(summary, "overwrite")
            self.assertIn("Needs attention", summary.read_text(encoding="utf-8"))

    def test_invalid_source_refused_before_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            shutil.copytree(DOCS / "studio-demo", source)
            with (source / "dashboard.html").open("ab") as f:
                f.write(b"tamper")
            output = root / "output.html"
            with self.assertRaises(ValueError):
                save_dashboard(source, output)
            with self.assertRaises(ValueError):
                save_comparison(source, DOCS / "studio-demo", output)
            self.assertFalse(output.exists())

    def test_different_scope_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "out.html"
            with self.assertRaises(ValueError):
                save_comparison(DOCS / "studio-demo", DOCS / "studio-extended-demo", output)
            self.assertFalse(output.exists())
