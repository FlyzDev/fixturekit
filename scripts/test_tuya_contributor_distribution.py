"""Rehearse the exact starter outside the source checkout."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "docs/downloads/fixturekit-tuya-contributor-a9.zip"


class StarterTests(unittest.TestCase):
    def test_distribution(self):
        subprocess.run([sys.executable, str(ROOT / "scripts/export_tuya_contributor.py")],
                       check=True, capture_output=True)
        digest = hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()
        self.assertEqual(ARCHIVE.with_suffix(".zip.sha256").read_text().split()[0], digest)
        with tempfile.TemporaryDirectory(prefix="tuya starter ") as tmp:
            root = Path(tmp)
            with zipfile.ZipFile(ARCHIVE) as z:
                self.assertEqual(sorted(z.namelist()), sorted([
                    "LICENSE", "README.md", "diagnostic.json", "diagnostic-rejected.json",
                    "prepare_tuya.py", "requirements.txt", "test_prepare_tuya.py",
                ]))
                z.extractall(root)
            review = root / "review"
            review.mkdir()
            def call(filename):
                return subprocess.run([sys.executable, "-I", str(root / "prepare_tuya.py"),
                                       filename, "--output-dir", str(review)],
                                      cwd=root, capture_output=True, text=True)
            rejected = call("diagnostic-rejected.json")
            self.assertEqual(rejected.returncode, 1, rejected.stderr)
            self.assertFalse(list(review.iterdir()))
            self.assertNotIn("SYNTHETIC_ONLY", rejected.stdout + rejected.stderr)
            accepted = call("diagnostic.json")
            self.assertEqual(accepted.returncode, 0, accepted.stderr)
            output = review / "cz_DemoPlug01.json"
            original = output.read_bytes()
            self.assertEqual(call("diagnostic.json").returncode, 2)
            self.assertEqual(output.read_bytes(), original)
            subprocess.run([sys.executable, "-m", "unittest", "discover", "-v"],
                           cwd=root, check=True)


if __name__ == "__main__":
    unittest.main()
