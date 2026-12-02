"""Inventory boundaries for the disposable pre-commit consumer."""
from pathlib import Path
import subprocess
import tempfile
import unittest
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


if __name__ == "__main__":
    unittest.main()
