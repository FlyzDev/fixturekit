from pathlib import Path
import tempfile
import unittest

from examples.studio.desktop_history import import_current, open_history, select_snapshot

DOCS = Path(__file__).resolve().parents[2] / "docs"


class DesktopHistoryTests(unittest.TestCase):
    def test_import_and_select_verified_snapshots(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(open_history(root), [])
            import_current(root, "baseline", DOCS / "studio-demo")
            import_current(root, "current", DOCS / "studio-attention-demo")
            rows = open_history(root)
            self.assertEqual([(r["name"], r["status"]) for r in rows],
                             [("baseline", "pass"), ("current", "error")])
            self.assertEqual(select_snapshot(root, "baseline"), root / "baseline")
            self.assertEqual(select_snapshot(root, "current"), root / "current")
            with self.assertRaises(FileExistsError):
                import_current(root, "baseline", DOCS / "studio-attention-demo")
            self.assertEqual(open_history(root), rows)

    def test_stale_selection_and_invalid_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            import_current(root, "baseline", DOCS / "studio-demo")
            with (root / "baseline" / "dashboard.html").open("ab") as f:
                f.write(b"tamper")
            with self.assertRaises(ValueError):
                select_snapshot(root, "baseline")
            with self.assertRaises(ValueError):
                import_current(root, "current", DOCS / "studio-demo")
            self.assertFalse((root / "current").exists())

    def test_invalid_name_and_missing_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(ValueError):
                import_current(root, "../escape", DOCS / "studio-demo")
            with self.assertRaises(OSError):
                import_current(root, "current", root / "missing")
            self.assertEqual(open_history(root), [])
