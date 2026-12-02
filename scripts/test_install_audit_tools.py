"""Regression tests for isolated audit-tool installation boundaries."""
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


if __name__ == "__main__":
    unittest.main()
