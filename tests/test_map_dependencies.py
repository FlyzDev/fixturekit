import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("map_dependencies", Path(__file__).resolve().parents[1] / "scripts/map_dependencies.py")
mapping = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mapping)


class DependencyMapTests(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(mapping.normalize("Some_Package[extra]==2.0"), "some-package")
        self.assertEqual(mapping.normalize("foo.bar>=1"), "foo-bar")
        with self.assertRaises(ValueError):
            mapping.normalize("")

    def test_map_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "homeassistant/components/demo"
            path.mkdir(parents=True)
            file = path / "manifest.json"
            rows = [{"domain": "demo", "json_fixtures": "4"}]
            file.write_text(json.dumps({"domain": "demo", "requirements": ["Some_Package[extra]==2.0"]}))
            self.assertEqual(mapping.map_rows(rows, root), [{"domain":"demo","package":"some-package",
                "requirement":"Some_Package[extra]==2.0","json_fixtures":"4"}])
            file.write_text(json.dumps({"domain":"demo"}))
            self.assertEqual(mapping.map_rows(rows, root)[0]["package"], "")
            file.write_text(json.dumps({"domain":"other"}))
            with self.assertRaises(ValueError):
                mapping.map_rows(rows, root)
