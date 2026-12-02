from pathlib import Path
import shutil
import tempfile
import unittest

from examples.studio.desktop_workspace import create_demo_workspace, BASELINE, CURRENT
from examples.studio.history import list_snapshots
from examples.studio.compare_collections import compare

DOCS = Path(__file__).resolve().parents[2] / "docs"


class WorkspaceTests(unittest.TestCase):
    def test_complete_demo_and_disclosure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "workspace"
            history, a, b = create_demo_workspace(root)
            self.assertEqual((a.name, b.name), (BASELINE, CURRENT))
            self.assertEqual({r["status"] for r in list_snapshots(history)}, {"pass", "error"})
            for path, source in ((a, "studio-demo"), (b, "studio-attention-demo")):
                self.assertEqual(len(list(path.iterdir())), 6)
                for file in path.iterdir():
                    self.assertEqual(file.read_bytes(), (DOCS / source / file.name).read_bytes())
            self.assertIn("Not evidence of a real regression", (root / "README.txt").read_text())
            self.assertEqual(compare(a, b)["reports"][2]["change"], "regression")

    def test_duplicate_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "workspace"
            create_demo_workspace(root)
            original = (root / "README.txt").read_bytes()
            with self.assertRaises(FileExistsError):
                create_demo_workspace(root)
            self.assertEqual((root / "README.txt").read_bytes(), original)

    def test_invalid_demo_creates_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs = root / "docs"
            shutil.copytree(DOCS / "studio-demo", docs / "studio-demo")
            shutil.copytree(DOCS / "studio-attention-demo", docs / "studio-attention-demo")
            with (docs / "studio-attention-demo/dashboard.html").open("ab") as f:
                f.write(b"tamper")
            with self.assertRaises(ValueError):
                create_demo_workspace(root / "workspace", docs=docs)
            self.assertFalse((root / "workspace").exists())
