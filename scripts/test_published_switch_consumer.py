"""Portable export boundaries; no installation or network."""
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import run_published_switch_consumer as runner


class ExportTests(unittest.TestCase):
    def test_exact_portable_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            out = runner.export(Path(directory) / "export")
            actual = {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()}
            self.assertEqual(actual, {"README.md", "LICENSE", "test-tools.txt", "published.txt",
                "scripts/tplink_trace.py", "examples/tplink-replay/test_switch_replay.py",
                "examples/tplink-replay/switch-trace.json"})

    def test_existing_output_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            marker = out / "keep.txt"
            marker.write_text("untouched")
            with self.assertRaises(FileExistsError):
                runner.export(out)
            self.assertEqual(marker.read_text(), "untouched")

    def test_wrong_trace_hash_creates_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "export"
            with patch.object(runner, "TRACE_HASH", "0" * 64):
                with self.assertRaisesRegex(ValueError, "trace hash"):
                    runner.export(out)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
