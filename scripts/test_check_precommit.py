"""Inventory boundaries for the disposable pre-commit consumer."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile
from unittest.mock import patch

import check_precommit as hook


class InventoryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.cache = self.root / "cache"
        self.cache.mkdir()
        (self.cache / "repo1/py_env-python3.12").mkdir(parents=True)

    def test_exact_single_environment(self):
        output = "iot-fixturekit==0.1.0a8\npip==26.3\n"
        with patch.object(hook, "run", return_value=subprocess.CompletedProcess([], 0, output, "")) as child:
            self.assertEqual(hook.hook_inventory(self.cache, self.root, {}), output)
            self.assertEqual(child.call_args.args[0][1:3], ["-I", "-c"])

    def test_ambiguous_environment_rejected(self):
        (self.cache / "repo2/py_env-python3.12").mkdir(parents=True)
        with patch.object(hook, "run") as child:
            with self.assertRaisesRegex(ValueError, "environment count"):
                hook.hook_inventory(self.cache, self.root, {})
            child.assert_not_called()

    def test_failed_or_incomplete_inventory_rejected(self):
        for code, output in ((1, "iot-fixturekit==0.1.0a8\n"), (0, "pip==26.3\n"),
                             (0, "iot-fixturekit==0.1.0a8\niot-fixturekit==0.1.0a8\n"),
                             (0, "invalid\n")):
            with self.subTest(code=code, output=output):
                with patch.object(hook, "run", return_value=subprocess.CompletedProcess([], code, output, "")):
                    with self.assertRaises(ValueError):
                        hook.hook_inventory(self.cache, self.root, {})

    def test_existing_inventory_preserved(self):
        path = self.root / "keep.txt"
        path.write_text("untouched")
        with self.assertRaises(FileExistsError):
            hook.check(path)
        self.assertEqual(path.read_text(), "untouched")


class WheelhouseTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.house = self.root / "wheels"
        self.house.mkdir()
        self.wheel = self.house / "setuptools-1.2.3-py3-none-any.whl"
        self.wheel.write_bytes(b"synthetic wheel")
        self.digest = hashlib.sha256(self.wheel.read_bytes()).hexdigest()
        self.addCleanup(patch.stopall)
        patch.object(hook, "setuptools_lock",
                     return_value=("1.2.3", {self.digest}, "synthetic lock")).start()

    def test_verified_backend(self):
        self.assertEqual(hook.verify_wheelhouse(self.house), self.digest)

    def test_tampered_backend_rejected(self):
        self.wheel.write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            hook.verify_wheelhouse(self.house)

    def test_extra_backend_rejected(self):
        (self.house / "extra.whl").touch()
        with self.assertRaisesRegex(ValueError, "unexpected"):
            hook.verify_wheelhouse(self.house)

    def test_inherited_index_and_virtualenv_config_removed(self):
        with patch.object(hook, "verify_seed_pip", return_value=("26.3", self.digest)), patch.object(hook, "virtualenv_seed_directory", return_value=self.root):
            env = hook.locked_hook_env(
            {"PATH": "/test", "PIP_INDEX_URL": "https://example.invalid",
             "PIP_EXTRA_INDEX_URL": "https://example.invalid",
             "PIP_NO_BUILD_ISOLATION": "1", "VIRTUALENV_DOWNLOAD": "1",
             "PRE_COMMIT_HOME": "/cache"}, self.house, self.root)
        for key in ("PIP_INDEX_URL", "PIP_EXTRA_INDEX_URL",
                    "PIP_NO_BUILD_ISOLATION", "VIRTUALENV_DOWNLOAD"):
            self.assertNotIn(key, env)
        self.assertEqual(env["PIP_NO_INDEX"], "1")
        self.assertEqual(env["PIP_FIND_LINKS"], self.house.resolve().as_uri())
        self.assertEqual(env["PIP_CONFIG_FILE"], os.devnull)
        self.assertEqual(env["VIRTUALENV_NO_DOWNLOAD"], "1")
        self.assertEqual(env["VIRTUALENV_PIP"], "26.3")
        self.assertEqual(env["VIRTUALENV_NO_SETUPTOOLS"], "1")
        self.assertEqual(env["PRE_COMMIT_HOME"], "/cache")


class SeedTests(unittest.TestCase):
    def test_seed_digest_and_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            wheel = directory / "pip-26.3-py3-none-any.whl"
            wheel.write_bytes(b"synthetic pip")
            digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
            with patch.object(hook, "package_lock", return_value=("26.3", {digest}, "")):
                self.assertEqual(hook.verify_seed_pip(directory), ("26.3", digest))
                wheel.write_bytes(b"tampered")
                with self.assertRaisesRegex(ValueError, "hash mismatch"):
                    hook.verify_seed_pip(directory)
                wheel.unlink()
                with self.assertRaisesRegex(ValueError, "missing"):
                    hook.verify_seed_pip(directory)


class InstalledSeedTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.site = self.root / "site"
        self.site.mkdir()
        self.wheel = self.root / "seed.whl"
        files = {"pip/__init__.py": b"synthetic", "pip-26.3.dist-info/METADATA": b"metadata",
                 "pip-26.3.dist-info/RECORD": b"wheel record"}
        with zipfile.ZipFile(self.wheel, "w") as archive:
            for name, content in files.items():
                archive.writestr(name, content)
                path = self.site / name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(content)
        (self.site / "pip-26.3.dist-info/RECORD").write_bytes(b"installed record")

    def test_payload_matches_with_rewritten_record(self):
        self.assertEqual(hook.verify_installed_pip(self.site, self.wheel, "26.3"), 2)

    def test_changed_or_missing_payload_rejected(self):
        path = self.site / "pip/__init__.py"
        path.write_bytes(b"tampered!")
        with self.assertRaisesRegex(ValueError, "payload mismatch"):
            hook.verify_installed_pip(self.site, self.wheel, "26.3")
        path.unlink()
        with self.assertRaisesRegex(ValueError, "payload mismatch"):
            hook.verify_installed_pip(self.site, self.wheel, "26.3")

    def test_extra_source_rejected(self):
        (self.site / "pip/extra.py").touch()
        with self.assertRaisesRegex(ValueError, "unexpected installed"):
            hook.verify_installed_pip(self.site, self.wheel, "26.3")


if __name__ == "__main__":
    unittest.main()
