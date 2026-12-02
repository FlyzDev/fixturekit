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
                    if name == "README.md":
                        self.assertIn(b"Alpha 8", archive.read(name))
                    elif name == ".github/workflows/fixture-audit.yml":
                        self.assertIn(exporter.PIN.strip().encode("ascii"), archive.read(name))
                    else:
                        self.assertEqual(archive.read(name), source.read_bytes())

    def test_alpha9_pin_and_workflow_match(self):
        with tempfile.TemporaryDirectory() as directory:
            a, b = [Path(directory) / name for name in ("a.zip", "b.zip")]
            exporter.export(a, "a9")
            exporter.export(b, "a9")
            self.assertEqual(a.read_bytes(), b.read_bytes())
            with zipfile.ZipFile(a) as archive:
                self.assertEqual(archive.read("requirements.txt"), exporter.PINS["a9"].encode("ascii"))
                self.assertIn(exporter.PINS["a9"].strip().encode("ascii"),
                              archive.read(".github/workflows/fixture-audit.yml"))
                self.assertIn(b"Alpha 9", archive.read("README.md"))
                self.assertEqual(archive.read("fixtures/plugwise/device.xml"),
                                 exporter.SOURCES["fixtures/plugwise/device.xml"].read_bytes())

    def test_current_templates_match_alpha10_and_public_archives(self):
        pin = exporter.CURRENT_WORKFLOW_PIN.encode("ascii")
        for name in ("fixture-audit.yml", "fixture-audit-groups.yml"):
            content = (exporter.CI / name).read_bytes()
            self.assertIn(pin, content)
            for historic in exporter.PINS.values():
                self.assertNotIn(historic.strip().encode("ascii"), content)
        with tempfile.TemporaryDirectory() as directory:
            for version in ("a8", "a9"):
                target = Path(directory) / (version + ".zip")
                exporter.export(target, version)
                published = exporter.ROOT / "docs/downloads" / ("fixturekit-mixed-starter-" + version + ".zip")
                self.assertEqual(target.read_bytes(), published.read_bytes())
                if version == "a9":
                    with zipfile.ZipFile(target) as archive:
                        for name, source in exporter.SOURCES.items():
                            expected = source.read_bytes()
                            if name == ".github/workflows/fixture-audit.yml":
                                expected = expected.replace(pin, exporter.PINS["a9"].strip().encode("ascii"))
                            self.assertEqual(archive.read(name), expected)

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
