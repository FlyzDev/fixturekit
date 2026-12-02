"""Execute the documented no-checkout projection with an installed package."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ProjectionQuickstartTests(unittest.TestCase):
    def test_documented_example(self):
        document = (ROOT / "QUICKSTART.md").read_text(encoding="utf-8")
        section = document.split("## Project a synthetic response without cloning\n", 1)[1]
        fence = chr(96) * 3
        code = section.split(fence + "python\n", 1)[1].split(fence, 1)[0]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            demo = root / "project_demo.py"
            demo.write_text(code, encoding="utf-8")
            result = subprocess.run([sys.executable, "-I", str(demo)], cwd=root,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            output = root / "projected-demo.json"
            self.assertEqual(json.loads(output.read_text()), {
                "schema_version": 1, "profile": "demo",
                "data": {"on": True, "power_w": 42.5}})
            original = output.read_bytes()
            repeat = subprocess.run([sys.executable, "-I", str(demo)], cwd=root,
                                    capture_output=True, text=True)
            self.assertNotEqual(repeat.returncode, 0)
            self.assertEqual(output.read_bytes(), original)
            for invalid in ('-1', '"42.5"'):
                output.unlink()
                demo.write_text(code.replace('"power_w": 42.5, "note"',
                                             '"power_w": ' + invalid + ', "note"'),
                                encoding="utf-8")
                result = subprocess.run([sys.executable, "-I", str(demo)], cwd=root,
                                        capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("FixtureError", result.stderr)
                self.assertFalse(output.exists())
                output.write_bytes(original)


if __name__ == "__main__":
    unittest.main()
