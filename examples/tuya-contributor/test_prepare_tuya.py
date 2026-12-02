import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from prepare_tuya import MEDIA_CODES, prepare, MediaRejected

SCRIPT = Path(__file__).with_name("prepare_tuya.py").resolve()


def diagnostic():
    return {"data": {"category": "cz", "product_id": "DemoPlug01",
                     "id": "SYNTHETIC_ID", "terminal_id": "SYNTHETIC_TERMINAL",
                     "home_assistant": {"demo": True},
                     "status": {"switch_1": True, "device_info": "SYNTHETIC_ONLY"}}}


class PreparationTests(unittest.TestCase):
    def test_projection_nonmutation(self):
        raw = diagnostic()
        old = copy.deepcopy(raw)
        name, payload = prepare(raw)
        self.assertEqual(raw, old)
        self.assertEqual(name, "cz_DemoPlug01.json")
        self.assertEqual(json.loads(payload), {"category": "cz", "product_id": "DemoPlug01",
                                             "status": {"switch_1": True, "device_info": ""}})

    def test_all_media_codes(self):
        for key in MEDIA_CODES:
            for value in ("SYNTHETIC_ONLY", "", None, {}, False, "<redacted>"):
                with self.subTest(key=key, value=value):
                    raw = diagnostic()
                    raw["data"]["status"][key] = value
                    with self.assertRaises(MediaRejected):
                        prepare(raw)
            raw = diagnostic()
            raw["data"]["status"][key] = "**REDACTED**"
            self.assertEqual(json.loads(prepare(raw)[1])["status"][key], "**REDACTED**")

    def run_cli(self, root, raw):
        source = root / "diagnostic.json"
        source.write_text(json.dumps(raw), encoding="utf-8")
        return subprocess.run([sys.executable, "-I", str(SCRIPT), str(source),
                               "--output-dir", str(root / "review")],
                              capture_output=True, text=True)

    def test_cli_create_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "review").mkdir()
            raw = diagnostic()
            first = self.run_cli(root, raw)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(json.loads(first.stdout)["manual_review_required"], True)
            target = root / "review/cz_DemoPlug01.json"
            old = target.read_bytes()
            raw["data"]["status"]["switch_1"] = False
            second = self.run_cli(root, raw)
            self.assertEqual(second.returncode, 2)
            self.assertEqual(target.read_bytes(), old)

    def test_cli_rejections_no_output_or_input_echo(self):
        for key, value, expected in [("doorbell_pic", "SYNTHETIC_ONLY", 1),
                                      ("password", "SYNTHETIC_ONLY", 1)]:
            with self.subTest(key=key), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "review").mkdir()
                raw = diagnostic()
                raw["data"]["status"][key] = value
                result = self.run_cli(root, raw)
                self.assertEqual(result.returncode, expected, result.stderr)
                self.assertNotIn(value, result.stderr + result.stdout)
                self.assertEqual(list((root / "review").iterdir()), [])

    def test_invalid_input_and_filename(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "review").mkdir()
            raw = diagnostic()
            raw["data"]["product_id"] = "../outside"
            result = self.run_cli(root, raw)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(list((root / "review").iterdir()), [])
            source = root / "bad.json"
            source.write_text("{", encoding="utf-8")
            result = subprocess.run([sys.executable, "-I", str(SCRIPT), str(source),
                                     "--output-dir", str(root / "review")],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(list((root / "review").iterdir()), [])


if __name__ == "__main__":
    unittest.main()

