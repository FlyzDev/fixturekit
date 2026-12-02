"""Regression checks for the isolated research lock preparation."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import build_habluetooth_wheel as hab
import build_pyric_wheel as pyric
import build_pyturbojpeg_wheel as jpeg
from prepare_tplink_candidate import prepare, LOCK


class PreparationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.base, self.jpeg, self.output = root / "base", root / "jpeg", root / "out"
        self.jpeg.mkdir()
        (self.base / "wheels").mkdir(parents=True)
        self.manifests = {}
        for module, directory, name in (
            (hab, self.base / "wheels", "habluetooth-7.2.2-test.whl"),
            (pyric, self.base / "wheels", "pyric-0.1.6.3-test.whl"),
            (jpeg, self.jpeg, "pyturbojpeg-1.8.3-py3-none-any.whl"),
        ):
            path = directory / name
            path.write_bytes(name.encode())
            self.manifests[module.SOURCE_NAME] = {
                "source_sha256": module.SOURCE_SHA256, "wheel": name,
                "wheel_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        (self.base / "wheel-manifests.json").write_text(json.dumps({
            k: v for k, v in self.manifests.items() if k != jpeg.SOURCE_NAME
        }))
        (self.jpeg / "build-manifest.json").write_text(json.dumps(self.manifests[jpeg.SOURCE_NAME]))

    def test_only_three_hashes_replaced(self):
        prepare(self.base, self.jpeg, self.output)
        expected = LOCK.read_text()
        for data in self.manifests.values():
            expected = expected.replace("--hash=sha256:" + data["source_sha256"],
                                        "--hash=sha256:" + data["wheel_sha256"])
        self.assertEqual((self.output / "tplink.txt").read_text(), expected)
        self.assertEqual(len(list((self.output / "wheels").iterdir())), 3)
        with self.assertRaises(FileExistsError):
            prepare(self.base, self.jpeg, self.output)

    def test_stable_only_three_hashes_replaced(self):
        prepare(self.base, self.jpeg, self.output, stable=True)
        expected = LOCK.with_name("requirements-stable.txt").read_text()
        for data in self.manifests.values():
            expected = expected.replace("--hash=sha256:" + data["source_sha256"],
                                        "--hash=sha256:" + data["wheel_sha256"])
        self.assertEqual((self.output / "tplink.txt").read_text(), expected)
        self.assertIn("homeassistant==2026.12.0 ", expected)
        self.assertNotIn("2026.12.0b6", expected)

    def test_tampered_wheel_rejected(self):
        next(self.jpeg.glob("*.whl")).write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            prepare(self.base, self.jpeg, self.output)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
