"""Deterministic portable starter export regressions."""
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import zipfile
import export_group_consumer as exporter


class ExportTests(unittest.TestCase):
    def test_exact_inventory_and_reproducibility(self):
        with tempfile.TemporaryDirectory() as directory:
            a, b = [Path(directory) / name for name in ("a.zip", "b.zip")]
            exporter.export(a)
            exporter.export(b)
            self.assertEqual(a.read_bytes(), b.read_bytes())
            with zipfile.ZipFile(a) as archive:
                self.assertEqual(archive.namelist(), sorted(set(exporter.SOURCES) | {"requirements.txt"}))
                self.assertEqual(archive.read("requirements.txt"), exporter.PIN.encode("ascii"))
                self.assertIsNone(archive.testzip())
                for name, source in exporter.SOURCES.items():
                    self.assertEqual(archive.read(name), source.read_bytes())

    def test_existing_output_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "existing.zip"
            target.write_bytes(b"keep")
            with self.assertRaises(FileExistsError):
                exporter.export(target)
            self.assertEqual(target.read_bytes(), b"keep")

    def test_invalid_source_prevents_creation(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "new.zip"
            with patch.object(exporter, "MAX_MEMBER", 1), self.assertRaises(ValueError):
                exporter.export(target)
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
