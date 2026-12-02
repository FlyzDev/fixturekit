from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import shutil
import tempfile
import unittest

from examples.studio.history import add, list_snapshots, main, name_check
from examples.studio.verify_collection import verify

DOCS = Path(__file__).resolve().parents[2] / "docs"


class HistoryTests(unittest.TestCase):
    def test_saved_bytes_and_named_comparison(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "history"
            source = Path(tmp) / "source"
            shutil.copytree(DOCS / "studio-demo", source)
            baseline = add(root, "baseline", source)
            current = add(root, "current", DOCS / "studio-attention-demo")
            self.assertEqual(baseline["status"], "pass")
            self.assertEqual(current["status"], "error")
            for p in (root / "baseline").iterdir():
                self.assertEqual(p.read_bytes(), (source / p.name).read_bytes())
            self.assertFalse((root / "baseline" / "index.html").exists())
            shutil.rmtree(source)
            self.assertEqual(list_snapshots(root), [baseline, current])
            output = Path(tmp) / "comparison.html"
            self.assertEqual(main(["--history", str(root), "compare", "baseline", "current",
                                   "--format", "html", "--output", str(output)]), 0)
            self.assertIn("New execution error", output.read_text(encoding="utf-8"))
            self.assertEqual(verify(root / "baseline")["report_status"], "pass")

    def test_duplicate_rejected_and_invalid_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "history"
            add(root, "same", DOCS / "studio-demo")
            with self.assertRaises(FileExistsError):
                add(root, "same", DOCS / "studio-attention-demo")
            self.assertEqual(verify(root / "same")["report_status"], "pass")
            for name in ("../escape", "CON", "con", "lpt1", ".", "a/b", "a"*49):
                with self.assertRaises(ValueError):
                    name_check(name)

    def test_tamper_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "history"
            add(root, "baseline", DOCS / "studio-demo")
            with (root / "baseline" / "dashboard.html").open("ab") as f:
                f.write(b"tamper")
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
                self.assertEqual(main(["--history", str(root), "list"]), 2)
            self.assertEqual(out.getvalue(), "")
            self.assertNotIn(tmp, err.getvalue())

    def test_invalid_import_creates_no_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "history"
            with self.assertRaises(OSError):
                add(root, "missing", Path(tmp) / "missing")
            self.assertFalse(root.exists())

    def test_same_content_distinct_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "history"
            a = add(root, "a", DOCS / "studio-demo")
            b = add(root, "b", DOCS / "studio-demo")
            self.assertEqual(a["manifest_sha256"], b["manifest_sha256"])
            self.assertEqual(len(list_snapshots(root)), 2)
