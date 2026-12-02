"""Regression tests for isolated audit-tool installation boundaries."""
import hashlib
import json
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import install_audit_tools as installer


class InstallTests(unittest.TestCase):
    def test_wrong_python_creates_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "out"
            with patch.object(installer.sys, "version_info", (3, 11, 9)):
                with self.assertRaisesRegex(ValueError, "Python"):
                    installer.install(output)
            self.assertFalse(output.exists())

    def test_existing_output_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            marker = output / "keep"
            marker.write_text("untouched")
            with patch.object(installer.sys, "version_info", (3, 12, 0)), patch.object(
                installer.subprocess, "run"
            ) as child:
                with self.assertRaises(FileExistsError):
                    installer.install(output)
            child.assert_not_called()
            self.assertEqual(marker.read_text(), "untouched")


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = b"synthetic pip wheel"
        self.digest = hashlib.sha256(self.data).hexdigest()
        self.item = {"filename": "pip-26.3-py3-none-any.whl",
                     "packagetype": "bdist_wheel",
                     "digests": {"sha256": self.digest},
                     "url": "https://files.pythonhosted.org/wheel.whl",
                     "size": len(self.data)}
        self.lock = self.root / "lock.txt"
        self.lock.write_text("pip==26.3 " + chr(92) + chr(10)
                             + "    --hash=sha256:" + self.digest + chr(10))
        self.addCleanup(patch.stopall)
        patch.object(installer, "LOCK", self.lock).start()

    def metadata(self):
        return json.dumps({"urls": [self.item]}).encode()

    def test_bootstrap_uses_target_interpreter_without_reexec(self):
        target = self.root / "env/Scripts/python.exe"
        wheel = self.root / self.item["filename"]
        command = installer.bootstrap_install_command(target, wheel)
        self.assertEqual(command[:3], [str(target), "-I", "-c"])
        self.assertEqual(command[4:6], [str(wheel), "install"])
        self.assertNotIn("--python", command)
        self.assertIn("--require-hashes", command)
        self.assertIn("--only-binary", command)

    def test_verified_wheel_written(self):
        with patch.object(installer, "fetch_bytes", side_effect=[self.metadata(), self.data]) as fetch:
            result = installer.bootstrap_pip(self.root)
        self.assertEqual(result.read_bytes(), self.data)
        self.assertEqual(fetch.call_count, 2)

    def test_wrong_metadata_digest_stops_before_download(self):
        self.item["digests"]["sha256"] = "0" * 64
        with patch.object(installer, "fetch_bytes", return_value=self.metadata()) as fetch:
            with self.assertRaisesRegex(ValueError, "metadata not in lock"):
                installer.bootstrap_pip(self.root)
        self.assertEqual(fetch.call_count, 1)

    def test_tampered_wheel_not_written(self):
        with patch.object(installer, "fetch_bytes", side_effect=[self.metadata(), b"tampered"]):
            with self.assertRaisesRegex(ValueError, "wheel mismatch"):
                installer.bootstrap_pip(self.root)
        self.assertFalse((self.root / self.item["filename"]).exists())

    def test_untrusted_urls_rejected(self):
        for url in ("http://pypi.org/file", "https://pypi.org.example/file",
                    "https://pypi.org@evil.example/file", "https://pypi.org/file?x=1"):
            with self.subTest(url=url), self.assertRaisesRegex(ValueError, "unexpected bootstrap URL"):
                installer.fetch_bytes(url, "pypi.org", 100)


if __name__ == "__main__":
    unittest.main()
