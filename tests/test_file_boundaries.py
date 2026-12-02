"""Local file safety across projection, conversion and audit entry points."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from iot_fixturekit._files import read_bounded_file
from iot_fixturekit.audit import audit_file
from iot_fixturekit.cli import read_json
from iot_fixturekit.core import FixtureError


class FileBoundariesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.policy = self.root / "policy.json"
        self.policy.write_text('{"type":"boolean"}')
        self.output = self.root / "output"
        self.output.mkdir()

    def test_exact_limit_and_oversize_before_read(self):
        path = self.root / "input"
        path.write_bytes(b"1234")
        self.assertEqual(read_bounded_file(path, 4), b"1234")
        with patch("iot_fixturekit._files.os.fdopen") as open_handle:
            with self.assertRaises(ValueError):
                read_bounded_file(path, 3)
            open_handle.assert_not_called()

    def test_directory_rejected_for_each_file_format(self):
        for name, profile in (("directory.json", "generic"), ("directory.txt", "generic"),
                              ("directory.xml", "plugwise")):
            path = self.root / name
            path.mkdir()
            with self.subTest(name=name), self.assertRaises(ValueError):
                audit_file(path, profile)
        with self.assertRaises(FixtureError):
            read_json(self.root / "directory.json")

    def test_final_symlinks_rejected_without_reading_target(self):
        target = self.root / "target.json"
        target.write_text("true")
        link = self.root / "link.json"
        try:
            link.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation unavailable")
        with self.assertRaises(FixtureError):
            read_json(link)
        with self.assertRaises(ValueError):
            audit_file(link)
        self.assertEqual(read_json(target), True)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "POSIX FIFO")
    def test_fifo_cli_rejection_without_writer_or_disclosure(self):
        fifo = self.root / "synthetic-private-name.json"
        os.mkfifo(fifo)
        text_fifo = self.root / "synthetic-private-name.txt"
        xml_fifo = self.root / "synthetic-private-name.xml"
        os.mkfifo(text_fifo)
        os.mkfifo(xml_fifo)
        cases = [
            ("cli", [str(fifo), "--policy", str(self.policy), "--profile", "demo"]),
            ("cli", [str(self.policy), "--policy", str(fifo), "--profile", "demo"]),
            ("audit", [str(fifo)]),
            ("audit", [str(text_fifo)]),
            ("audit", [str(xml_fifo), "--profile", "plugwise"]),
            ("audit", [str(self.policy), "--policy", str(fifo)]),
            ("tuya", [str(fifo), "--output-dir", str(self.output)]),
        ]
        for module, args in cases:
            with self.subTest(module=module, args=args):
                result = subprocess.run(
                    [sys.executable, "-m", "iot_fixturekit." + module, *args],
                    capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertNotIn("synthetic-private-name", result.stdout + result.stderr)
                self.assertNotIn(str(self.root), result.stdout + result.stderr)
        self.assertEqual(list(self.output.iterdir()), [])
