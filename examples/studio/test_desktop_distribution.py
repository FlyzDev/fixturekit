import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "docs/downloads/fixturekit-studio-desktop-p2.pyz"


class DesktopDistributionTests(unittest.TestCase):
    def test_archive_and_isolated_commands(self):
        subprocess.run([sys.executable, str(ROOT / "scripts/export_studio_desktop.py")],
                       check=True, capture_output=True)
        self.assertEqual(hashlib.sha256(APP.read_bytes()).hexdigest(),
                         APP.with_suffix(".pyz.sha256").read_text().split()[0])
        with zipfile.ZipFile(APP) as z:
            self.assertEqual(len(z.namelist()), 34)
            self.assertEqual(len(set(z.namelist())), 34)
            self.assertNotIn("examples/studio/run_all.py", z.namelist())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app = root / "Studio P2.pyz"
            shutil.copyfile(APP, app)

            def call(*args, expected=0):
                r = subprocess.run([sys.executable, "-I", str(app), *args],
                                   cwd=root, capture_output=True, text=True)
                self.assertEqual(r.returncode, expected, r.stderr)
                return r.stdout

            self.assertIn("desktop offline tools (p2)", call("--help"))
            self.assertIn("usage:", call("desktop", "--help"))
            call("demo", "--output-dir", "baseline")
            call("authored-demo", "--output-dir", "current", expected=2)
            self.assertIn('"report_status": "error"', call("verify", "current"))
            call("compare", "baseline", "current", "--format", "html", "--output", "comparison.html")
            call("run", "--output-dir", "never", expected=2)
            self.assertFalse((root / "never").exists())

    def test_packaged_workspace_uses_embedded_demo(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app = root / "app.pyz"
            shutil.copyfile(APP, app)
            code = """
import sys, runpy
from pathlib import Path
sys.path.insert(0, sys.argv.pop(1))
from examples.studio import desktop, desktop_workspace
def exercise(args):
    assert args == []
    h,a,b=desktop_workspace.create_demo_workspace(Path("workspace"))
    assert a.name == "historical-baseline" and b.name == "authored-current"
    assert "regression" in desktop.markdown(desktop.compare(a,b))
    return 0
desktop.main=exercise
sys.argv=["app.pyz","desktop"]
runpy.run_path(str(Path("app.pyz").resolve()),run_name="__main__")
"""
            r = subprocess.run([sys.executable, "-I", "-c", code, str(app)],
                               cwd=root, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("Not evidence of a real regression",
                          (root / "workspace/README.txt").read_text())
